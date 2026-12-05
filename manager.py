# ==========================================================

# ORGSIM AI - MANAGER / ORCHESTRATOR

# ==========================================================



from ollama import chat, Client

import time

import re

from config.agent_registry import LEGACY_ROUTES, reporting_path, validate_registry

from evidence_validation import full_report_issues, validation_instructions







from agents import (

    hr_agent,

    finance_agent,

    marketing_agent,

    cto_agent

)



from state import (

    create_state,

    add_agent_result,

    format_state_for_manager

)





from model_config import get_model





# ==========================================================

# AVAILABLE SPECIALISTS

#

# FUNCTIONALITY: SPECIALIST REGISTRY

# Maps Manager decisions to the four executable departmental specialist agents.

# ==========================================================



# Validate hierarchy on startup; retain the existing four executable routes.

validate_registry()



SPECIALISTS = {

    "HR": hr_agent,

    "FINANCE": finance_agent,

    "MARKETING": marketing_agent,

    "CTO": cto_agent

}





VALID_DECISIONS = {

    "HR",

    "FINANCE",

    "MARKETING",

    "CTO",

    "FINAL"

}





# ==========================================================

# CLEAN MANAGER DECISION

#

# FUNCTIONALITY: MANAGER OUTPUT VALIDATION & NORMALIZATION

# Converts imperfect local-LLM routing output into a valid specialist or FINAL decision.

# ==========================================================



def clean_decision(raw_text):

    """

    Convert model output into one valid Manager decision.

    """



    text = (

        raw_text

        or ""

    ).strip().upper()





    # Perfect response.

    if text in VALID_DECISIONS:

        return text





    # Handle responses such as:

    #

    # "I choose FINANCE"

    # "MARKETING."

    # "Next: CTO"

    #

    # without failing the workflow.



    words = (

        text

        .replace(".", " ")

        .replace(",", " ")

        .replace(":", " ")

        .replace("-", " ")

        .split()

    )





    for decision in [

        "HR",

        "FINANCE",

        "MARKETING",

        "CTO",

        "FINAL"

    ]:



        if decision in words:

            return decision





    return None





# ==========================================================

# MANAGER DECISION

#

# FUNCTIONALITY: DYNAMIC LLM-BASED MULTI-AGENT ORCHESTRATION

# Lets the Manager inspect the current organizational state and autonomously select the next relevant specialist instead of following a fixed order.

# ==========================================================



def manager_decision(state):

    """

    Decide which specialist should run next.



    This function includes retries because local LLMs

    may occasionally return an empty response.

    """



    state_text = format_state_for_manager(

        state

    )





    # ------------------------------------------------------

    # PRIMARY MANAGER PROMPT

    # ------------------------------------------------------



    prompt = f"""

You are the Manager Agent of OrgSim AI.



Your job is ONLY to decide which specialist

should work NEXT.



AVAILABLE SPECIALISTS:



HR

Handles:

employees, turnover, attendance,

hiring, workload and staffing.



FINANCE

Handles:

revenue, expenses, profitability,

budgets and financial performance.



MARKETING

Handles:

sales, customers, campaigns,

customer acquisition and growth.



CTO

Handles:

system performance, infrastructure,

technical incidents and cybersecurity.





You may choose:



HR

FINANCE

MARKETING

CTO

FINAL





DECISION RULES:



1. Read the original management problem.



2. Read all specialist findings collected so far.



3. Select the specialist whose expertise is most

   useful for the NEXT unresolved part of the problem.



4. Do not follow a fixed order.



5. Do not automatically call every specialist.



6. A previously used specialist may be called again

   only when NEW findings from another department

   create a meaningful reason for reassessment.



7. Do not repeat a specialist merely to obtain

   another version of the same answer.



8. Choose FINAL only when enough specialist evidence

   exists to answer the overall management problem.



9. If NO specialist has been called yet and the

   original query clearly requires organizational

   analysis, DO NOT choose FINAL.



10. If the query involves several departments,

    continue gathering relevant perspectives until

    the overall problem can be answered.



11. You are choosing the next action.

    Do NOT answer the business question.



12. Return EXACTLY ONE WORD.





CURRENT STATE:



{state_text}



FAILED SPECIALISTS (do not select again in this workflow):

{state.get("failed_agents", [])}





Return exactly one of:



HR

FINANCE

MARKETING

CTO

FINAL

"""





    # ------------------------------------------------------

    # TRY MANAGER DECISION

    # ------------------------------------------------------



    max_attempts = 3





    for attempt in range(

        1,

        max_attempts + 1

    ):



        print(

            f"\n[MANAGER DECISION ATTEMPT {attempt}]"

        )





        response = chat(

            model=get_model(),

            messages=[

                {

                    "role": "user",

                    "content": prompt

                }

            ],

            think=False,

            options={

                "temperature": 0,

                "num_predict": 64

            }

        )





        raw_output = (

            response.message.content

            or ""

        ).strip()





        print(

            "[RAW MANAGER OUTPUT]"

        )



        print(

            repr(raw_output)

        )





        decision = clean_decision(

            raw_output

        )





        if decision and decision in state.get("failed_agents", []):

            print("[MANAGER WARNING] Skipping previously failed specialist:", decision)

            decision = None



        if decision:



            # ----------------------------------------------

            # DO NOT ALLOW EMPTY WORKFLOW -> FINAL

            # ----------------------------------------------



            if (

                decision == "FINAL"

                and not state["agent_results"]

                and not state.get("failed_agents")

            ):



                print(

                    "[MANAGER WARNING]"

                )



                print(

                    "FINAL rejected because no "

                    "specialist has run yet."

                )



            else:



                return decision





        else:



            print(

                "[MANAGER WARNING]"

            )



            print(

                "Manager returned an empty or "

                "invalid decision."

            )





        # --------------------------------------------------

        # SIMPLIFY PROMPT FOR NEXT RETRY

        # --------------------------------------------------



        prompt = f"""

Choose the NEXT OrgSim specialist for this

management problem.



Available choices:



HR

FINANCE

MARKETING

CTO

FINAL



HR = employees and workforce

FINANCE = money, expenses and profitability

MARKETING = sales, customers and campaigns

CTO = technology and infrastructure



FINAL means enough specialist analysis has

already been collected.



If no specialist has run yet, do NOT choose FINAL.



Original query:



{state["original_query"]}



Agents already called:



{state["agents_called"]}



Failed specialists (do not select): {state.get("failed_agents", [])}



Return ONE WORD ONLY.

"""





    # ======================================================

    # FALLBACK ROUTING

    #

    # FUNCTIONALITY: RELIABLE FALLBACK SPECIALIST ROUTING

    # Provides rule-based backup routing only when the LLM Manager repeatedly fails to return a valid decision.

    # ======================================================

    #

    # We should NOT convert an empty decision to FINAL.

    #

    # If Gemma fails after all retries, select a reasonable

    # starting specialist using the original query.

    #

    # This fallback is only for reliability.

    # Normal routing remains LLM-driven.

    # ======================================================



    print(

        "\n[MANAGER FALLBACK ROUTING - SAFETY ONLY]"

    )





    query = (

        state["original_query"]

        .lower()

    )





    # ------------------------------------------------------

    # Fallback candidates are filtered by failed specialists, even when no

    # successful specialist has yet been recorded in shared state.

    failed = set(state.get("failed_agents", []))

    available = [name for name in SPECIALISTS if name not in failed]

    if not available:

        return "FINAL"



    signals = {

        "CTO": ("server", "technology", "technical", "infrastructure", "system", "security", "cyber", "cloud"),

        "HR": ("employee", "staff", "turnover", "hiring", "attendance", "workload", "retention"),

        "MARKETING": ("sales", "customer", "marketing", "campaign", "advertising", "market"),

        "FINANCE": ("cost", "expense", "revenue", "profit", "budget", "financial"),

    }

    unused = [name for name in available if name not in state["agents_called"]]

    for name in unused:

        if any(word in query for word in signals[name]):

            print("Fallback selected:", name)

            return name

    if state["agent_results"]:

        return "FINAL"

    # No specialist matches the request: do not randomly route to an unrelated one.

    return "FINAL"





# ==========================================================

# FINAL AGGREGATION

#

# FUNCTIONALITY: CROSS-DEPARTMENT MANAGEMENT SYNTHESIS

# Combines completed specialist findings into one evidence-based management response with findings, risks, opportunities, and actions.

# ==========================================================



def _compact_specialist_report(report, max_chars=2200):

    """Keep meaningful specialist evidence without sending whole memos to Ollama."""

    text = (report or "").strip()

    # Remove invented memo dates and other presentation-only metadata.

    lines = []

    for line in text.splitlines():

        if re.match(r"^\s*(?:\*\*)?(?:date|to|from|subject)\s*:", line, re.I):

            continue

        if line.strip() in ("**MEMORANDUM**", "---"):

            continue

        lines.append(line)

    text = "\n".join(lines)

    if len(text) <= max_chars:

        return text

    # Preserve the beginnings of each key section instead of truncating only the end.

    sections = re.split(r"(?=^\s*#{2,4}\s+|^\s*\*\*\d*\.?\s*(?:Important Findings|Risks|Recommended Actions))", text, flags=re.M | re.I)

    if len(sections) > 1:

        per_section = max(300, max_chars // len(sections))

        text = "\n".join(part[:per_section].rstrip() for part in sections if part.strip())

    return text[:max_chars].rstrip() + "\n[Further details available in specialist report.]"





def _aggregation_fallback(state):

    """Return actual completed reports if the synthesis model cannot finish."""

    sections = [

        f"### {item['agent']} Findings\n\n{item['result']}"

        for item in state.get("agent_results", [])

        if item.get("agent") != "SYSTEM" and item.get("result")

    ]

    if not sections:

        return "## Analysis incomplete\n\nNo validated specialist findings are available."

    return (

        "## Management Analysis (Synthesis Unavailable)\n\n"

        "The final synthesis could not be completed. The validated specialist "

        "reports are provided below without inventing a consolidated decision.\n\n"

        + "\n\n".join(sections)

    )





def generate_final_response(state):

    """Bounded final LLM synthesis, with timing, validation and safe fallback."""

    if not state.get("agent_results"):

        return _aggregation_fallback(state)



    currency = "unspecified"

    context = "\n\n".join(

        f"AGENT: {item['agent']}\n{_compact_specialist_report(item.get('result', ''))}"

        for item in state["agent_results"] if item.get("agent") != "SYSTEM"

    )

    # Cap the total context as a second safeguard against excessive inference time.

    context = context[:11000]

    query = str(state.get("original_query", ""))[:1600]

    prompt = f"""You are OrgSim AI's management report synthesizer.

Use ONLY the specialist evidence below. Do not add company facts.

{validation_instructions()}

Do not include a report date, memo header, or invented timeline.

A budget is not cash available; contract value minus budget is not realized profit.

Marketing-attributed revenue is not booked sales revenue.

A capacity or workload concern needs evidence, not an invented threshold.

Currency for this analysis: {currency}. If unspecified, do not name a currency.

The Main dataset has no project assignments, contracts, leads, legal register or support tickets. Do not invent them.\nDo not compare incomplete years as full years. Distinguish recorded periods from current conditions.\nMonthly overtime is not weekly overtime. Do not equate inactive customers with confirmed churn.

Use these exact five headings and finish every section:

## Executive Summary

## Main Findings

## Key Risks

## Opportunities

## Priority Actions

Write a concise, evidence-based report. State missing evidence explicitly.

ORIGINAL REQUEST:

{query}

SPECIALIST FINDINGS:

{context}

"""

    # Client timeout is a request-level bound, not a promise of an exact wall-clock limit.

    client = Client(timeout=120.0)

    for attempt in range(1, 4):

        print(f"\n[FINAL AGGREGATION ATTEMPT {attempt}]", flush=True)

        print(f"[AGGREGATION INPUT] {len(prompt)} characters", flush=True)

        started = time.perf_counter()

        try:

            response = client.chat(

                model=get_model(),

                messages=[{"role": "user", "content": prompt}],

                think=False,

                options={"temperature": 0.1, "num_predict": 2048, "num_ctx": 16384},

            )

            result = (response.message.content or "").strip()
            print(
                "[OLLAMA GENERATION]",
                "done_reason:", getattr(response, "done_reason", None),
                "output_tokens:", getattr(response, "eval_count", None),
                flush=True
            )

            print(f"[AGGREGATION TIME] {time.perf_counter()-started:.2f}s", flush=True)

        except Exception as exc:

            print(f"[AGGREGATION ERROR] {type(exc).__name__}: {exc}", flush=True)

            # Avoid another long inference request after a timeout.

            return _aggregation_fallback(state)



        if result:

            issues = full_report_issues(result, {"currency": currency}, kind="final")

            if not issues:

                print("[FINAL AGGREGATION SUCCESS]", flush=True)

                return result

            print("[FINAL EVIDENCE VALIDATION]", issues, flush=True)

            prompt += "\nRevise the complete report to fix: " + "; ".join(issues)

        else:

            print("[AGGREGATOR WARNING] Empty response", flush=True)

            prompt += "\nReturn a complete report with all five headings; do not return empty text."



    print("[AGGREGATION FALLBACK] Using completed specialist reports", flush=True)

    return _aggregation_fallback(state)





# ==========================================================

# UI PROVENANCE

#

# FUNCTIONALITY: MULTI-AGENT EXPLAINABILITY & CONTRIBUTION TRACKING

# Builds transparent UI metadata showing the workflow path and each specialist's supporting contribution.

# ==========================================================



AGENT_UI = {

    "HR": {

        "label": "HR",

        "icon": "👥",

        "focus": "Workforce, workload, attendance, retention and hiring"

    },

    "FINANCE": {

        "label": "Finance",

        "icon": "💰",

        "focus": "Revenue, profitability, expenses and budgets"

    },

    "MARKETING": {

        "label": "Marketing",

        "icon": "📣",

        "focus": "Sales, customers, campaigns and market growth"

    },

    "CTO": {

        "label": "CTO",

        "icon": "💻",

        "focus": "System performance, infrastructure, incidents and security"

    }

}





def build_ui_result(state, final_response):

    """

    Return the final answer together with transparent workflow

    provenance for the Streamlit UI.



    The final response remains a Manager synthesis. Specialist

    reports are shown as supporting contributions, not as exact

    sentence-level attribution.

    """



    contributions = []



    for item in state["agent_results"]:

        agent = item.get("agent")



        if agent == "SYSTEM":

            continue



        meta = AGENT_UI.get(

            agent,

            {

                "label": agent,

                "icon": "🤖",

                "focus": "Specialist organizational analysis"

            }

        )



        contributions.append(

            {

                "agent": agent,

                "label": meta["label"],

                "icon": meta["icon"],

                "focus": meta["focus"],

                "report": item.get("result", "")

            }

        )



    return {

        "response": final_response,

        "workflow": list(state["agents_called"]),

        "contributions": contributions,

        "organizational_paths": [reporting_path(LEGACY_ROUTES[a]) for a in state["agents_called"] if a in LEGACY_ROUTES]

    }





def is_unusable_specialist_report(result):

    low = (result or "").lower()

    return any(term in low for term in (

        "specialist report could not be validated",

        "specialist model could not produce",

        "reached the maximum number of reasoning/tool steps",

        "specialist failed:",

        "specialist returned no written analysis",

    ))





# ==========================================================

# MAIN ORGSIM WORKFLOW

#

# FUNCTIONALITY: END-TO-END MANAGER ORCHESTRATION LOOP

# Coordinates Manager decisions, specialist handoffs, shared-state updates, final synthesis, workflow events, and safety limits.

# ==========================================================



def _legacy_run_orgsim(user_query, on_event=None):



    def emit(event_type, **data):

        if on_event is not None:

            on_event(

                {

                    "type": event_type,

                    **data

                }

            )



    emit("workflow_started")



    print("\n")

    print("=" * 60)

    print("ORGSIM AI - MANAGER WORKFLOW")

    print("=" * 60)





    state = create_state(

        user_query

    )

    state["failed_agents"] = []





    last_agent = None

    repeated_decisions = 0





    # Prevent repeated rejected decisions from creating

    # an endless loop without increasing current_step.

    manager_cycles = 0



    max_manager_cycles = (

        state["max_steps"] * 3

    )





    while (

        state["current_step"]

        < state["max_steps"]

        and manager_cycles

        < max_manager_cycles

    ):



        manager_cycles += 1





        print(

            "\n[MANAGER EVALUATING STATE]"

        )

        emit("manager_evaluating")





        decision = manager_decision(

            state

        )





        print(

            "\n[MANAGER DECISION]"

        )



        print(

            decision

        )



        emit(

            "manager_decision",

            decision=decision

        )





        # ==================================================

        # FINAL

        #

        # FUNCTIONALITY: FINAL-DECISION & AGGREGATION CONTROL

        # Accepts FINAL only when specialist evidence exists, then triggers the management-level synthesis.

        # ==================================================



        if decision == "FINAL":



            # Never aggregate an empty state.

            if not state["agent_results"] and state.get("failed_agents"):

                final_response = "## Analysis incomplete\n\nNo validated specialist findings are available."

                state["final_response"] = final_response

                emit("workflow_completed", workflow=list(state["agents_called"]))

                return build_ui_result(state, final_response)

            if not state["agent_results"]:



                print(

                    "\n[MANAGER WARNING]"

                )



                print(

                    "FINAL rejected because no "

                    "specialist results exist."

                )



                continue





            print(

                "\n[MANAGER AGGREGATING RESULTS]"

            )

            emit("manager_aggregating")





            final_response = (

                generate_final_response(

                    state

                )

            )





            state["final_response"] = (

                final_response

            )





            print(

                "\n"

                + "=" * 60

            )



            print(

                "FINAL MANAGEMENT RESPONSE"

            )



            print(

                "=" * 60

            )



            print(

                final_response

            )





            print(

                "\n[WORKFLOW PATH]"

            )





            if state["agents_called"]:



                print(

                    " -> ".join(

                        state["agents_called"]

                    )

                    + " -> FINAL"

                )



            else:



                print(

                    "MANAGER -> FINAL"

                )





            emit(

                "workflow_completed",

                workflow=list(state["agents_called"])

            )

            return build_ui_result(state, final_response)





        # ==================================================

        # IMMEDIATE REPETITION PROTECTION

        #

        # FUNCTIONALITY: DUPLICATE SPECIALIST CALL PROTECTION

        # Prevents the Manager from immediately calling the same specialist again without new cross-department evidence.

        # ==================================================



        if decision == last_agent and state["agent_results"]:

            repeated_decisions += 1

            print(f"[MANAGER REPETITION WARNING] {decision} repeated")

            if repeated_decisions >= 2:

                print("[MANAGER RECOVERY] Stopping redundant handoffs")

                emit("manager_aggregating")

                final_response = generate_final_response(state)

                state["final_response"] = final_response

                emit("workflow_completed", workflow=list(state["agents_called"]))

                return build_ui_result(state, final_response)

            # One constrained retry without polluting specialist results.

            continue

        repeated_decisions = 0





        # ==================================================

        # GET SPECIALIST

        #

        # FUNCTIONALITY: DYNAMIC SPECIALIST RESOLUTION

        # Converts the Manager's selected department into the corresponding executable specialist function.

        # ==================================================



        specialist = (

            SPECIALISTS.get(

                decision

            )

        )





        if specialist is None:



            print(

                "\n[MANAGER ERROR]"

            )



            print(

                "Unknown specialist:",

                decision

            )



            continue





        # ==================================================

        # HANDOFF

        #

        # FUNCTIONALITY: MANAGER-TO-SPECIALIST CONTEXT HANDOFF

        # Passes the original problem and accumulated cross-department context to the selected specialist.

        # ==================================================



        print(

            "\n[HANDOFF]"

        )



        print(

            f"MANAGER -> {decision}"

        )



        emit(

            "handoff",

            to_agent=decision

        )





        previous_findings = (

            format_state_for_manager(

                state

            )

        )





        specialist_query = f"""

ORIGINAL MANAGEMENT REQUEST:



{user_query}





CURRENT CROSS-DEPARTMENT CONTEXT:



{previous_findings}





You are being called by the OrgSim Manager.



Analyze ONLY the part of the management problem

that belongs to your specialist role.



Use your database tools whenever company-specific

evidence is required.



Do NOT attempt to solve another department's work.



Consider previous specialist findings when they

are relevant to your analysis.



If new findings from another department change

the interpretation of your own area, explain

that relationship.



Return a concise specialist report containing:



1. Important findings

2. Risks or opportunities

3. Recommended actions



Do not dump raw database records.

"""





        # ==================================================

        # RUN SPECIALIST

        #

        # FUNCTIONALITY: SPECIALIST EXECUTION & FAILURE RECOVERY

        # Runs the selected specialist and converts failures or empty results into safe written outcomes.

        # ==================================================



        try:



            result = specialist(

                specialist_query,

                on_event=on_event

            )





        except Exception as error:



            result = (

                f"{decision} specialist failed: "

                f"{error}"

            )





        # Ensure state never receives None.

        result = (

            result

            or (

                f"{decision} specialist returned "

                f"no written analysis."

            )

        )





        print(

            "\n[HANDOFF COMPLETE]"

        )



        print(

            f"{decision} -> MANAGER"

        )



        emit(

            "handoff_complete",

            from_agent=decision

        )





        # ==================================================

        # UPDATE STATE

        #

        # FUNCTIONALITY: SHARED ORGANIZATIONAL STATE UPDATE

        # Stores the specialist result and execution history so future Manager decisions use accumulated evidence.

        # ==================================================



        if is_unusable_specialist_report(result):

            print(f"[MANAGER WARNING] {decision} report unusable; excluding from state")

            state["failed_agents"].append(decision)

            emit("specialist_failed", agent=decision)

            # Continue dynamically to another specialist when possible.

            # Never contaminate shared state with an invalid report.

            if len(state["failed_agents"]) >= len(SPECIALISTS):

                emit("manager_aggregating")

                if state["agent_results"]:

                    final_response = generate_final_response(state)

                    final_response += "\n\n**Incomplete analysis:** Some specialists failed validation."

                else:

                    final_response = "## Analysis incomplete\n\nNo specialist produced a validated report."

                state["final_response"] = final_response

                emit("workflow_completed", workflow=list(state["agents_called"]))

                return build_ui_result(state, final_response)

            last_agent = None

            repeated_decisions = 0

            continue



        add_agent_result(

            state,

            decision,

            result

        )





        print(

            "\n[STATE UPDATED]"

        )



        print(

            "Completed specialist analyses:",

            state["current_step"]

        )



        print(

            "Agents called:",

            state["agents_called"]

        )





        last_agent = decision





    # ======================================================

    # SAFETY LIMIT

    #

    # FUNCTIONALITY: ORCHESTRATION LOOP SAFETY LIMIT

    # Stops excessive Manager-Agent cycles and produces a final response from the evidence already collected.

    # ======================================================



    print(

        "\n[MANAGER SAFETY LIMIT REACHED]"

    )



    print(

        "Generating final response from "

        "available specialist findings."

    )



    emit("manager_aggregating")





    final_response = (

        generate_final_response(

            state

        )

    )





    state["final_response"] = (

        final_response

    )





    print(

        "\n"

        + "=" * 60

    )



    print(

        "FINAL MANAGEMENT RESPONSE"

    )



    print(

        "=" * 60

    )



    print(

        final_response

    )





    print(

        "\n[WORKFLOW PATH]"

    )





    if state["agents_called"]:



        print(

            " -> ".join(

                state["agents_called"]

            )

            + " -> FINAL"

        )



    else:



        print(

            "No specialist completed successfully."

        )





    emit(

        "workflow_completed",

        workflow=list(state["agents_called"])

    )

    return build_ui_result(state, final_response)



def run_orgsim(user_query, on_event=None):

    from company_orchestrator import run_company_workflow

    return run_company_workflow(user_query, on_event=on_event)

