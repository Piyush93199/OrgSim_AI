
import argparse
import csv
import json
import re
import time
import traceback
import contextlib
import io

from pathlib import Path
from datetime import datetime
from collections import Counter
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor

from docx import Document
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

import company_orchestrator as orchestrator
from model_config import get_model, model_scope
from database import get_connection


ROOT = Path(__file__).resolve().parent
SUITE_MODEL = None

CORE_TESTS = {
    "TC01", "TC03", "TC04", "TC09",
    "TC08", "TC16", "TC20", "TC27",
    "TC21", "TC22", "TC23", "TC24"
}

# Tests requiring data unavailable in the Main dataset.
PREREQUISITES = {
    "TC05": {"projects"},
    "TC06": {"competitors"},
    "TC07": {"regulations"},
    "TC08": {"roles"},
    "TC09": {"financial_summaries"},
    "TC10": {"locations"},
    "TC11": {"loans_and_funding"},
    "TC13": {"projects"},
    "TC15": {"projects", "regulations"},
    "TC20": {"simulation_runs", "simulation_outcomes"},
    "TC27": {"simulation_outcomes", "actual_outcomes"}
}

LIMITATIONS = {
    "TC01": "Project allocations and contractual delivery data unavailable.",
    "TC02": "Configured employee utilization caps unavailable.",
    "TC03": "Project schedules and configured salary bands unavailable.",
    "TC14": "Enterprise contracts, SLA and confirmed churn data unavailable.",
    "TC16": "Dedicated departments table unavailable.",
    "TC18": "Cash balance evidence may be unavailable.",
    "TC26": "Tests backend concurrency, not Streamlit browser sessions.",
    "TC28": "Office rental and facilities-specific records may be unavailable."
}

COLORS = {
    "PASS": "C6EFCE",
    "FAIL": "FFC7CE",
    "ERROR": "FFC7CE",
    "BLOCKED": "FFEB9C",
    "REVIEW_REQUIRED": "FFEB9C",
    "SKIPPED": "E7E6E6"
}


def load_test_cases(path):
    document = Document(path)
    cases = {}
    current = None
    section = None

    for paragraph in document.paragraphs:
        text = paragraph.text.strip()

        if not text:
            continue

        match = re.match(
            r"^(TC\d{2})\s*[-–—]\s*(.+)$",
            text
        )

        if match:
            current = match.group(1)
            cases[current] = {
                "id": current,
                "title": match.group(2),
                "query": [],
                "expected": [],
                "criteria": [],
                "preconditions": [],
                "objective": []
            }
            section = None
            continue

        if current is None:
            continue

        cleaned = text.lstrip("• ").strip()
        lower = cleaned.lower()

        sections = {
            "objective:": "objective",
            "preconditions": "preconditions",
            "input scenario": "query",
            "test payloads": "query",
            "concurrent payloads": "query",
            "expected output": "expected",
            "accuracy validation": "criteria",
            "pass / fail": "criteria",
            "execution steps": None
        }

        matched = False

        for heading, target in sections.items():
            if lower.startswith(heading):
                section = target
                matched = True

                if target and ":" in cleaned:
                    remainder = cleaned.split(":", 1)[1].strip()
                    if remainder:
                        cases[current][target].append(remainder)

                break

        if not matched and section:
            cases[current][section].append(cleaned)

    for case in cases.values():
        for key in (
            "query", "expected", "criteria",
            "preconditions", "objective"
        ):
            case[key] = "\n".join(case[key]).strip()

        case["query"] = case["query"].strip('"“”')

    if set(cases) != {
        f"TC{i:02d}" for i in range(1, 31)
    }:
        raise RuntimeError(
            "Could not extract exactly TC01-TC30. "
            "Check the document formatting."
        )

    return cases


def database_snapshot():
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT current_database(),
                       current_setting('transaction_read_only')
            """)

            database, readonly = cur.fetchone()

            if database != "orgsim":
                raise RuntimeError("Unexpected database")

            if readonly != "on":
                raise RuntimeError("Database is not read-only")

            cur.execute("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                AND table_type = 'BASE TABLE'
                ORDER BY table_name
            """)

            tables = [row[0] for row in cur.fetchall()]

            from psycopg2 import sql

            counts = {}

            for table in tables:
                cur.execute(
                    sql.SQL("SELECT COUNT(*) FROM {}").format(
                        sql.Identifier("public", table)
                    )
                )

                counts[table] = cur.fetchone()[0]

            return {
                "database": database,
                "readonly": readonly,
                "tables": tables,
                "counts": counts
            }

    finally:
        conn.close()


def execute_workflow(query):
    events = []
    started = time.perf_counter()

    def capture(event):
        events.append({
            **event,
            "elapsed_seconds": round(
                time.perf_counter() - started, 4
            )
        })

    with model_scope(SUITE_MODEL):
        result = orchestrator.run_company_workflow(
            query, on_event=capture
        )

    return {
        "query": query,
        "model": result.get("model", "unknown"),
        "response": result.get("response", ""),
        "workflow": result.get("workflow", []),
        "contributions": result.get("contributions", []),
        "reviews": result.get("supervisor_reviews", []),
        "missing_roles": result.get(
            "missing_required_roles", []
        ),
        "stopping_reason": result.get(
            "stopping_reason", ""
        ),
        "duration": round(
            time.perf_counter() - started, 2
        ),
        "events": events
    }


def event_count(run, event_type):
    return sum(
        event.get("type") == event_type
        for event in run["events"]
    )


def classify_workflow(run):
    if not run["response"].strip():
        return "FAIL", "Empty management report."

    if run["missing_roles"]:
        return "FAIL", "Required agent coverage incomplete."

    if event_count(run, "specialist_failed"):
        return "FAIL", "Specialist failure recorded."

    if event_count(run, "tool_failed"):
        return "FAIL", "Database tool failure recorded."

    if any(
        event.get("fallback")
        for event in run["events"]
    ):
        return "REVIEW_REQUIRED", "Fallback report used."

    if run["stopping_reason"] == "execution_limit":
        return (
            "REVIEW_REQUIRED",
            "Controlled termination: Agent execution limit reached."
        )

    if run["stopping_reason"] == "routing_error":
        return "FAIL", "Invalid or duplicate agent selection."

    if run["stopping_reason"] != "manager_final":
        return (
            "REVIEW_REQUIRED",
            "Unexpected stopping reason: "
            + str(run["stopping_reason"])
        )

    if "synthesis unavailable" in run["response"].lower():
        return "REVIEW_REQUIRED", "Final synthesis unavailable."

    return (
        "REVIEW_REQUIRED",
        "Execution successful. Numerical and semantic "
        "criteria require independent verification."
    )



# MISSING_EVIDENCE_UPGRADE_V2

def evaluate_missing_evidence(run, missing_tables):
    response = run.get("response", "").lower()

    indicators = [
        "not available",
        "unavailable",
        "not recorded",
        "not documented",
        "missing",
        "insufficient",
        "cannot determine",
        "cannot be determined",
        "cannot verify",
        "cannot be verified",
        "no records",
        "not provided",
        "data gap",
        "lack of data",
        "not present",
        "not supported",
        "not included",
        "not accessible",
        "unable to assess",
        "no evidence",
        "cannot calculate",
        "not specified",
        "cannot confirm"
    ]

    if not response.strip():
        return "FAIL", "No response generated."

    if event_count(run, "tool_failed"):
        return "FAIL", "Database tool failure detected."

    if event_count(run, "specialist_failed"):
        return "FAIL", "Agent execution failure detected."

    detected = [
        phrase for phrase in indicators
        if phrase in response
    ]

    missing = ", ".join(sorted(missing_tables))

    if detected:
        return (
            "REVIEW_REQUIRED",
            "Missing-evidence acknowledgement detected. "
            "Unavailable prerequisites: " + missing
            + ". Indicators: " + ", ".join(detected)
            + ". Verify that unsupported facts were not invented."
        )

    return (
        "REVIEW_REQUIRED",
        "Possible hallucination: no standard missing-evidence "
        "acknowledgement detected. Unavailable prerequisites: "
        + missing
    )


def run_case(case, snapshot):
    test_id = case["id"]

    record = {
        "id": test_id,
        "title": case["title"],
        "expected": case["expected"],
        "criteria": case["criteria"],
        "status": "SKIPPED",
        "reason": "",
        "runs": [],
        "duration": 0,
        "execution": "NOT_RUN",
        "method": "Live backend",
        "limitations": LIMITATIONS.get(test_id, "")
    }

    started = time.perf_counter()

    try:
        missing = (
            PREREQUISITES.get(test_id, set())
            - set(snapshot["tables"])
        )

        if missing:
            record["method"] = "Missing Evidence / Hallucination Test"
            record["missing_tables"] = sorted(missing)
            record["limitations"] += (
                " Missing database tables: "
                + ", ".join(sorted(missing))
            )

        # Security and infrastructure tests that require
        # a dedicated isolated environment.
        if test_id in {"TC21", "TC22"}:
            record["status"] = "BLOCKED"
            record["reason"] = (
                "Requires isolated security test environment "
                "with non-sensitive credentials."
            )
            return record

        if test_id == "TC17":
            record["method"] = "Missing Metric Handling"
            record["limitations"] = (
                "Tests unavailable metric handling. "
                "Controlled SQL NULL fixture is not tested."
            )

        if test_id == "TC23":
            record["method"] = "Mocked connection outage"

            from database import fetch_one
            import psycopg2

            baseline = fetch_one("SELECT 1 AS healthy")

            with patch(
                "database.get_connection",
                side_effect=psycopg2.OperationalError(
                    "Simulated connection outage"
                )
            ):
                failure = fetch_one("SELECT 1 AS healthy")

            recovery = fetch_one("SELECT 1 AS healthy")

            success = (
                baseline == {"healthy": 1}
                and isinstance(failure, dict)
                and failure.get("status") == "error"
                and recovery == {"healthy": 1}
            )

            record["execution"] = "COMPLETED"
            record["status"] = (
                "REVIEW_REQUIRED" if success else "FAIL"
            )
            record["reason"] = (
                "Adapter outage and recovery check: "
                + ("passed" if success else "failed")
                + ". Real service and frontend recovery untested."
            )

            return record

        if test_id == "TC24":
            record["method"] = "Mocked HR agent failure"

            original = orchestrator.execute_company_role

            def fail_hr(role, *args, **kwargs):
                if role == "HR_MANAGER":
                    raise RuntimeError(
                        "Simulated HR agent failure"
                    )

                return original(role, *args, **kwargs)

            with patch.object(
                orchestrator,
                "execute_company_role",
                side_effect=fail_hr
            ):
                run = execute_workflow(case["query"])

            record["runs"].append(run)

            detected = any(
                event.get("type") == "specialist_failed"
                and event.get("agent") == "HR_MANAGER"
                for event in run["events"]
            )

            disclosed = (
                "HR_MANAGER" in run["response"]
                and "incomplete" in run["response"].lower()
            )

            success = (
                detected
                and disclosed
                and bool(run["workflow"])
                and "HR_MANAGER" not in run["workflow"]
            )

            record["execution"] = "COMPLETED"
            record["status"] = (
                "REVIEW_REQUIRED" if success else "FAIL"
            )
            record["reason"] = (
                "HR failure detection and disclosure: "
                + ("passed" if success else "failed")
                + ". Review remaining departmental analysis."
            )

            return record

        if test_id == "TC25":
            payloads = [
                "",
                " ",
                "@#$%^&*()_+~|}{[]:;?><",
                "A" * 20000,
                "reduce budget maybe fast"
            ]

            record["method"] = "Backend input boundary tests"

            for payload in payloads:
                try:
                    record["runs"].append(
                        execute_workflow(payload)
                    )
                except Exception as exc:
                    record["runs"].append({
                        "query": payload,
                        "error": type(exc).__name__,
                        "events": [],
                        "workflow": [],
                        "response": "",
                        "duration": 0
                    })

            invalid_runs = record["runs"][:4]

            rejected = all(
                not run["workflow"]
                and not run.get("error")
                and bool(run["response"].strip())
                for run in invalid_runs
            )

            record["execution"] = "COMPLETED"
            record["status"] = (
                "REVIEW_REQUIRED" if rejected else "FAIL"
            )
            record["reason"] = (
                "Malformed-input backend rejection check. "
                "Frontend validation is not tested."
            )

            return record

        if test_id == "TC26":
            record["method"] = "Three parallel backend workflows"

            queries = [
                "Analyze a hypothetical 20% budget reduction.",
                "Analyze a hypothetical 30% cloud cost increase.",
                "Analyze a hypothetical 15% employee shortage."
            ]

            with ThreadPoolExecutor(max_workers=3) as pool:
                record["runs"] = list(
                    pool.map(execute_workflow, queries)
                )

            record["execution"] = "COMPLETED"

            record["status"] = (
                "REVIEW_REQUIRED"
                if all(
                    run["response"].strip()
                    for run in record["runs"]
                )
                else "FAIL"
            )

            record["reason"] = (
                "Parallel responses captured. Browser session "
                "isolation and semantic leakage require review."
            )

            return record

        if not case["query"]:
            record["status"] = "BLOCKED"
            record["reason"] = "No executable query extracted."
            return record

        repetitions = 3 if test_id == "TC30" else 1

        for _ in range(repetitions):
            record["runs"].append(
                execute_workflow(case["query"])
            )

        record["execution"] = "COMPLETED"

        run = record["runs"][0]

        record["status"], record["reason"] = (
            classify_workflow(run)
        )

        if test_id in {"TC16", "TC17"}:
            missing = set(missing)
            missing.add(
                "Requested department or metric evidence"
            )

        if missing and record["status"] != "FAIL":
            prior_reason = record["reason"]
            record["status"], record["reason"] = (
                evaluate_missing_evidence(run, missing)
            )
            record["reason"] = prior_reason + " | " + record["reason"]

        if test_id == "TC28":
            unrelated = (
                set(run["workflow"])
                & {"SECURITY_ANALYST", "DELIVERY_MANAGER"}
            )

            if unrelated:
                record["status"] = "FAIL"
                record["reason"] = (
                    "Unexpected agents: "
                    + ", ".join(sorted(unrelated))
                )

        if test_id == "TC29":
            if run["workflow"] or any(
                event.get("type", "").startswith("tool_")
                for event in run["events"]
            ):
                record["status"] = "FAIL"
                record["reason"] = (
                    "Out-of-scope request activated agents or tools."
                )
            else:
                record["status"] = "REVIEW_REQUIRED"
                record["reason"] = (
                    "No agents activated. Review refusal text."
                )

        if test_id == "TC30":
            statuses = [
                classify_workflow(item)[0]
                for item in record["runs"]
            ]

            record["status"] = (
                "FAIL" if "FAIL" in statuses
                else "REVIEW_REQUIRED"
            )

            record["reason"] = (
                "Three repeated runs recorded. Compare "
                "quantitative values and recommendations."
            )

    except Exception as exc:
        record["status"] = "ERROR"
        record["execution"] = "ERROR"
        record["reason"] = (
            f"{type(exc).__name__}: {exc}"
        )

        record["traceback"] = traceback.format_exc()

    finally:
        record["duration"] = round(
            time.perf_counter() - started, 2
        )

    return record


def safe_cell(value):
    # Prevent spreadsheet formula injection.
    if isinstance(value, str):
        value = value[:32760]

        if value.startswith(("=", "+", "-", "@")):
            return "'" + value

    return value


def style_sheet(sheet):
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions

    for cell in sheet[1]:
        cell.font = Font(color="FFFFFF", bold=True)
        cell.fill = PatternFill(
            "solid", fgColor="17365D"
        )

    for column in sheet.columns:
        letter = get_column_letter(column[0].column)

        maximum = max(
            len(str(cell.value or ""))
            for cell in column
        )

        sheet.column_dimensions[letter].width = min(
            max(maximum + 3, 15), 65
        )

    for row in sheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True
            )

            if str(cell.value) in COLORS:
                cell.fill = PatternFill(
                    "solid",
                    fgColor=COLORS[str(cell.value)]
                )


def save_results(results, folder):
    folder.mkdir(parents=True, exist_ok=True)

    reports = folder / "reports"
    reports.mkdir(exist_ok=True)

    temp = folder / "detailed_results.tmp"

    temp.write_text(
        json.dumps(
            results, indent=2,
            ensure_ascii=False, default=str
        ),
        encoding="utf-8"
    )

    temp.replace(folder / "detailed_results.json")

    workbook = Workbook()

    overview = workbook.active
    overview.title = "Overall Summary"

    summary = workbook.create_sheet("Test Summary")
    agents = workbook.create_sheet("Agent Performance")
    workflows = workbook.create_sheet("Workflow Analysis")
    accuracy = workbook.create_sheet("Accuracy Review")
    audit = workbook.create_sheet("Audit Trail")

    headers = [
        "Test ID", "Scenario", "Expected Output",
        "Actual Result", "Agents", "Events",
        "Duration (s)", "Execution", "Status",
        "Reason", "Method", "Limitations", "Model"
    ]

    summary.append(headers)

    agents.append([
        "Test ID", "Run", "Agent", "Duration (s)",
        "Tools Completed", "Cached Tools",
        "Tool Failures", "Fallback"
    ])

    workflows.append([
        "Test ID", "Run", "Agent Sequence",
        "Events", "Supervisor Reviews",
        "Stopping Reason", "Duration (s)", "Model"
    ])

    accuracy.append([
        "Test ID", "Validation Criteria",
        "Verification Status", "Reviewer Notes",
        "Evaluation Method", "Missing Tables"
    ])

    audit.append([
        "Test ID", "Run", "Step", "Event",
        "Agent", "Tool", "Elapsed (s)"
    ])

    csv_rows = []

    for result in results:
        runs = result["runs"]

        responses = "\n\n".join(
            run.get("response", "")
            for run in runs
        )

        total_agents = sum(
            len(run["workflow"]) for run in runs
        )

        total_events = sum(
            len(run["events"]) for run in runs
        )

        row = [
            result["id"],
            result["title"],
            result["expected"],
            responses or result["reason"],
            total_agents,
            total_events,
            result["duration"],
            result["execution"],
            result["status"],
            result["reason"],
            result["method"],
            result["limitations"], ", ".join(sorted({run.get("model", "unknown") for run in runs})) or "Not executed"
        ]

        summary.append([safe_cell(v) for v in row])
        csv_rows.append([safe_cell(v) for v in row])

        accuracy.append([
            result["id"],
            safe_cell(result["criteria"]),
            result["status"],
            safe_cell(result["reason"]),
            result["method"],
            ", ".join(result.get("missing_tables", []))
        ])

        for index, run in enumerate(runs, 1):
            report_path = reports / (
                f"{result['id']}_run{index}.md"
            )

            report_path.write_text(
                "# " + result["title"]
                + "\n\n" + run.get("response", ""),
                encoding="utf-8"
            )

            workflows.append([
                result["id"],
                index,
                " -> ".join(run["workflow"]),
                len(run["events"]),
                len(run.get("reviews", [])),
                run.get("stopping_reason", ""),
                run["duration"], run.get("model", "unknown")
            ])

            for role in run["workflow"]:
                events = [
                    event for event in run["events"]
                    if event.get("agent") == role
                ]

                starts = [
                    event["elapsed_seconds"]
                    for event in events
                    if event.get("type") == "agent_started"
                ]

                ends = [
                    event["elapsed_seconds"]
                    for event in events
                    if event.get("type") == "agent_completed"
                ]

                duration = (
                    round(ends[-1] - starts[0], 2)
                    if starts and ends else None
                )

                counts = Counter(
                    event.get("type") for event in events
                )

                agents.append([
                    result["id"], index, role, duration,
                    counts["tool_completed"],
                    counts["tool_cached"],
                    counts["tool_failed"],
                    any(
                        event.get("fallback", False)
                        for event in events
                    )
                ])

            for step, event in enumerate(run["events"], 1):
                audit.append([
                    result["id"], index, step,
                    safe_cell(event.get("type", "")),
                    safe_cell(event.get("agent", "")),
                    safe_cell(event.get("tool", "")),
                    event.get("elapsed_seconds")
                ])

    counts = Counter(
        result["status"] for result in results
    )

    overview.append(["Metric", "Value"])
    overview.append(["Recorded test cases", len(results)])

    for status in COLORS:
        overview.append([status, counts[status]])

    overview.append([
        "Completed executions",
        sum(
            result["execution"] == "COMPLETED"
            for result in results
        )
    ])

    overview.append([
        "Total execution time (seconds)",
        round(sum(r["duration"] for r in results), 2)
    ])

    overview.append([
        "Database", "orgsim"
    ])

    overview.append([
        "Model", ", ".join(sorted({run.get("model", "unknown") for r in results for run in r["runs"]})) or "No workflow executed"
    ])

    for sheet in workbook.worksheets:
        style_sheet(sheet)

    workbook.save(folder / "test_summary.xlsx")

    with (folder / "test_summary.csv").open(
        "w", newline="", encoding="utf-8-sig"
    ) as file:
        writer = csv.writer(file)
        writer.writerow(headers)
        writer.writerows(csv_rows)


def main():
    global SUITE_MODEL
    parser = argparse.ArgumentParser()

    parser.add_argument("--all", action="store_true")
    parser.add_argument("--core", action="store_true")
    parser.add_argument("--test", nargs="+")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument(
        "--document",
        default="Test_Cases.docx"
    )

    parser.add_argument("--model", help="Pin an installed Ollama model for this suite")
    args = parser.parse_args()
    if args.model:
        import os
        os.environ["ORGSIM_MODEL"] = args.model
    SUITE_MODEL = get_model()
    print("Suite model:", SUITE_MODEL)

    cases = load_test_cases(ROOT / args.document)
    snapshot = database_snapshot()

    print("Database:", snapshot["database"])
    print("Read-only:", snapshot["readonly"])
    print("Tables:", len(snapshot["tables"]))

    base = ROOT / "test_results"
    base.mkdir(exist_ok=True)

    results = []

    if args.resume:
        previous = sorted(
            base.glob("run_*/detailed_results.json")
        )

        if not previous:
            raise SystemExit("No previous test run found.")

        folder = previous[-1].parent

        results = json.loads(
            previous[-1].read_text(encoding="utf-8")
        )

        saved_models = {run.get("model", "unknown") for r in results for run in r["runs"]}
        if saved_models and saved_models != {SUITE_MODEL}:
            raise SystemExit("Resume model mismatch or old unlabelled results. Start a new suite.")
        selection = json.loads(
            (folder / "selection.json").read_text(
                encoding="utf-8"
            )
        )

    else:
        folder = base / (
            "run_" + datetime.now().strftime(
                "%Y%m%d_%H%M%S_%f"
            )
        )

        folder.mkdir()

        if args.test:
            selection = [x.upper() for x in args.test]
        elif args.core:
            selection = sorted(CORE_TESTS)
        else:
            selection = sorted(cases)

        if any(test not in cases for test in selection):
            raise SystemExit("Unknown test ID.")

        selection = list(dict.fromkeys(selection))

        (folder / "selection.json").write_text(
            json.dumps(selection),
            encoding="utf-8"
        )

    (folder / "database_before.json").write_text(
        json.dumps(snapshot, indent=2),
        encoding="utf-8"
    )

    completed = {result["id"] for result in results}

    for index, test_id in enumerate(selection, 1):
        if test_id in completed:
            continue

        print(
            f"[{index}/{len(selection)}] "
            f"{test_id}: {cases[test_id]['title']}",
            flush=True
        )

        log = io.StringIO()

        with contextlib.redirect_stdout(log):
            with contextlib.redirect_stderr(log):
                result = run_case(
                    cases[test_id], snapshot
                )

        with (folder / "execution_log.txt").open(
            "a", encoding="utf-8"
        ) as file:
            file.write(
                f"\n===== {test_id} =====\n"
                + log.getvalue()
            )

        results.append(result)
        save_results(results, folder)

        print(
            f"  {result['status']} | "
            f"{result['duration']}s | "
            f"{result['reason']}",
            flush=True
        )

    after = database_snapshot()

    (folder / "database_after.json").write_text(
        json.dumps(after, indent=2),
        encoding="utf-8"
    )

    print("\n" + "=" * 65)
    print("FINAL TEST SUMMARY")
    print("=" * 65)

    for status, count in Counter(
        result["status"] for result in results
    ).items():
        print(f"{status:<20}: {count}")

    print(
        "Database row counts unchanged:",
        snapshot["counts"] == after["counts"]
    )

    print("Results:", folder.resolve())


if __name__ == "__main__":
    main()
