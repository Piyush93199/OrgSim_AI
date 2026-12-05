"""Conservative evidence checks for OrgSim reports.

Flags unsupported currency notation, known invented operational claims, and
unreferenced numerical thresholds. Does not certify full factual correctness.
"""
import re
import json
from decimal import Decimal

CURRENCY_SYMBOLS = re.compile(r"(?<!\w)(?:USD|INR|EUR|GBP)\b|[$€£₹]", re.I)
UNVERIFIED_TECH = re.compile(r"\b(?:current|existing|our|the company's|we use|we have)\b[^.\n]{0,85}\b(?:auto[- ]scal(?:ing|er)|kubernetes|container orchestration)\b", re.I)
THRESHOLD = re.compile(r"\b(?:critical|official|established|mandatory|hard)\s+(?:capacity\s+)?threshold\b|\b(?:80|85|90|95)%\s+(?:critical|threshold|limit)\b|\b(?:critical|threshold|limit)\s+(?:of|at|is)\s+(?:80|85|90|95)%", re.I)


def evidence_issues(report, evidence=None):
    evidence = evidence or {}
    source = str(evidence).lower()
    issues = []
    currency = evidence.get("currency", "unspecified") if isinstance(evidence, dict) else "unspecified"
    if currency == "unspecified" and CURRENCY_SYMBOLS.search(report):
        issues.append("Currency not specified in source; remove currency symbols and codes.")
    if UNVERIFIED_TECH.search(report) and not any(term in source for term in ("autoscaling", "auto-scaling", "kubernetes")):
        issues.append("Existing autoscaling/containers are not established by source records.")
    if THRESHOLD.search(report) and not any(term in source for term in ("critical_threshold", "capacity_threshold", "official_threshold")):
        issues.append("Operational critical thresholds are not established by source records.")
    return issues


def validation_instructions():
    return ("Never assign a currency when currency is unspecified. "
            "Never claim an official capacity threshold unless recorded in evidence. "
            "Do not assert the company already uses autoscaling, Kubernetes, or other "
            "technologies without evidence. Distinguish measured findings, "
            "inferences, and proposed actions. Avoid causal claims without proof. Compare matching time periods; monthly overtime is not weekly overtime. Marketing attribution is not booked sales. Inactive customers are not confirmed churn. Do not compare partial and full years as growth or decline. Do not compare cumulative expenses to annual budgets. Company-wide margin is not product margin. Separate event types from affected systems. Use exact values and matching labels.")


# Detect unfinished reports without imposing a fixed word count on business analysis.
def report_completeness_issues(report, kind="specialist"):
    text = (report or "").strip()
    issues = []
    if len(text.split()) < (35 if kind == "specialist" else 85):
        issues.append("Report is too short to contain a substantive analysis.")
    if not re.search(r"[.!?](?:[\s*]+)?$", text) and not text.endswith(("**", "}")):
        issues.append("Report appears to end mid-sentence or without a completed conclusion.")
    low = text.lower()
    if kind == "specialist":
        groups = (
            ("finding", "analysis", "observation", "trend", "performance", "overview"),
            ("risk", "concern", "opportunit", "challenge", "issue"),
            ("recommend", "action", "priorit", "improv", "mitigat"),
        )
    else:
        groups = (
            ("executive summary",), ("main findings",),
            ("key risks",), ("opportunities",), ("priority actions",)
        )
    for group in groups:
        if not any(term in low for term in group):
            issues.append("Missing report component: " + group[0])
    return issues


# Flag strong unsupported assertions. These checks are heuristic, not proof.
UNSUPPORTED_CAPACITY = re.compile(
    r"\b(?:near(?:ing)?|approach(?:ing)?|at|reached)\s+(?:its |the )?"
    r"(?:maximum|full|critical|absolute)\s+capacity\b|"
    r"\b(?:will|certainly)\s+(?:crash|fail|run out of capacity)\b", re.I)
STRONG_CAUSAL = re.compile(
    r"\b(?:directly (?:causes?|contributes? to|results? in)|"
    r"proves? that|is (?:the )?cause of|caused by)\b", re.I)


def reasoning_issues(report, evidence=None):
    issues = []
    if UNSUPPORTED_CAPACITY.search(report or ""):
        issues.append("Do not assert maximum/critical capacity without a documented capacity limit.")
    if STRONG_CAUSAL.search(report or ""):
        issues.append("Strong causal claim detected; describe association or risk unless causal proof exists.")
    return issues


def full_report_issues(report, evidence=None, kind="specialist"):
    return (report_completeness_issues(report, kind)
            + evidence_issues(report, evidence)
            + reasoning_issues(report, evidence)
            + extra_evidence_issues(report, evidence))


# Report-field validation, independent of incidental keyword appearances.
def structured_report_issues(fields):
    if not isinstance(fields, dict):
        return ["Report must be a JSON object."]
    issues = []
    for key in ("findings", "risks", "recommendations"):
        value = fields.get(key)
        if not isinstance(value, list) or not value:
            issues.append(f"Missing nonempty {key} list.")
        elif not all(isinstance(x, str) and len(x.strip().split()) >= 5 for x in value):
            issues.append(f"{key} must contain substantive sentences.")
    return issues


def render_structured_report(fields):
    labels = (("findings", "Important Findings"),
              ("risks", "Risks or Opportunities"),
              ("recommendations", "Recommended Actions"))
    sections = []
    for key, title in labels:
        entries = [str(x).strip() for x in fields.get(key, []) if str(x).strip()]
        sections.append("### " + title + "\n" + "\n".join("- " + x for x in entries))
    return "\n\n".join(sections)


def source_numbers(evidence):
    """Gather numeric values from tool records; never invent missing units."""
    nums = set()
    def walk(obj):
        if isinstance(obj, dict):
            for value in obj.values(): walk(value)
        elif isinstance(obj, (list, tuple)):
            for value in obj: walk(value)
        elif isinstance(obj, (int, float, Decimal)) and not isinstance(obj, bool):
            nums.add(round(float(obj), 2))
    walk(evidence)
    return nums


UNSUPPORTED_UNITS = re.compile(r"\b(?:overtime|attendance)[^\n.]{0,65}\b(?:hours?\s*/\s*week|weekly overtime)\b|\b\d+(?:\.\d+)?\s*hours?\s*/\s*week\b", re.I)
UNSUPPORTED_CONCLUSIONS = re.compile(r"\b(?:proves?|confirmed cause|known entry points|directly impacts revenue|guarantees?|maximum capacity|actively being probed)\b", re.I)


def extra_evidence_issues(report, evidence=None):
    issues = []
    if UNSUPPORTED_UNITS.search(report or ""):
        issues.append("Do not assign weekly units to attendance/overtime data; records are monthly.")
    if UNSUPPORTED_CONCLUSIONS.search(report or ""):
        issues.append("Replace unproven causal, attack-attribution, or maximum-capacity assertions with cautious risks.")
    # Numeric figures are not rejected automatically: derived metrics can be valid.
    return issues


def parse_structured_response(content):
    text = (content or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.I).strip()
    try:
        value = json.loads(text)
        return value if isinstance(value, dict) else None
    except (ValueError, TypeError):
        pass
    decoder = json.JSONDecoder()
    for match in re.finditer(r"\{", text):
        try:
            value, _ = decoder.raw_decode(text[match.start():])
            if isinstance(value, dict):
                return value
        except ValueError:
            continue
    return None
