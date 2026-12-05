from ollama import chat
import json
from evidence_validation import (full_report_issues, validation_instructions,
    structured_report_issues, render_structured_report, parse_structured_response)

from tools import (
    # HR tools
    get_employee_data,
    get_turnover_data,
    get_attendance_data,
    get_hiring_data,

    # Finance tools
    get_financial_data,
    get_budget_data,
    get_expense_data,

    # Marketing tools
    get_campaign_data,
    get_sales_data,
    get_customer_data,

    # CTO tools
    get_system_metrics,
    get_incident_data,
    get_infrastructure_data,
    get_security_data,

    # Shared tool
    calculator
)



# ==========================================================
# MODEL
# ==========================================================

from model_config import get_model


# ==========================================================
# TOOL GROUPS
# FUNCTIONALITY: DEPARTMENT-SPECIFIC TOOL ACCESS / ROLE-BASED TOOL SEPARATION
# Each specialist is restricted to tools relevant to its own department.
# ==========================================================
#
# Each specialist receives only the tools that belong
# to its own department.
# ==========================================================


HR_TOOLS = [
    get_employee_data,
    get_turnover_data,
    get_attendance_data,
    get_hiring_data
]


FINANCE_TOOLS = [
    get_financial_data,
    get_budget_data,
    get_expense_data,
    calculator
]


MARKETING_TOOLS = [
    get_campaign_data,
    get_sales_data,
    get_customer_data,
    calculator
]


CTO_TOOLS = [
    get_system_metrics,
    get_incident_data,
    get_infrastructure_data,
    get_security_data
]


# ==========================================================
# AVAILABLE PYTHON FUNCTIONS
# FUNCTIONALITY: TOOL REGISTRY / DYNAMIC TOOL EXECUTION
# Maps the tool name selected by the LLM to the actual executable Python function.
# ==========================================================
#
# Agent returns the name of the tool it wants to call.
#
# This dictionary maps that name to the actual
# Python function.
# ==========================================================


AVAILABLE_FUNCTIONS = {

    # HR
    "get_employee_data":
        get_employee_data,

    "get_turnover_data":
        get_turnover_data,

    "get_attendance_data":
        get_attendance_data,

    "get_hiring_data":
        get_hiring_data,


    # Finance
    "get_financial_data":
        get_financial_data,

    "get_budget_data":
        get_budget_data,

    "get_expense_data":
        get_expense_data,


    # Marketing
    "get_campaign_data":
        get_campaign_data,

    "get_sales_data":
        get_sales_data,

    "get_customer_data":
        get_customer_data,


    # CTO
    "get_system_metrics":
        get_system_metrics,

    "get_incident_data":
        get_incident_data,

    "get_infrastructure_data":
        get_infrastructure_data,

    "get_security_data":
        get_security_data,


    # Shared
    "calculator": calculator,
}


# ==========================================================
# COMPANY-DATA GROUNDING RULES
# FUNCTIONALITY: ANTI-HALLUCINATION COMPANY-DATA GROUNDING
# Defines which department-owned tools count as valid organizational evidence.
# ==========================================================

# At least one department-owned data tool must run before a
# specialist may make factual claims about the actual company.
# Calculator alone does not count as organizational evidence.


GROUNDING_TOOLS = {
    "HR AGENT": {
        "get_employee_data",
        "get_turnover_data",
        "get_attendance_data",
        "get_hiring_data",
    },
    "FINANCE AGENT": {
        "get_financial_data",
        "get_budget_data",
        "get_expense_data",
    },
    "MARKETING AGENT": {
        "get_campaign_data",
        "get_sales_data",
        "get_customer_data",
    },
    "CTO AGENT": {
        "get_system_metrics",
        "get_incident_data",
        "get_infrastructure_data",
        "get_security_data",
    },
}


def has_department_evidence(agent_name, tools_used):
    required = GROUNDING_TOOLS.get(agent_name, set())
    return any(tool_name in required for tool_name in tools_used)


# ==========================================================
# COMMON AGENT TOOL LOOP
# FUNCTIONALITY: AUTONOMOUS TOOL SELECTION + ITERATIVE AGENT REASONING LOOP
# The LLM decides whether tools are needed, Python executes them, and results return to the LLM.
# ==========================================================
#
# Flow:
#
# Agent
#   ↓
# Gemma decides whether data is required
#   ↓
# Tool selected
#   ↓
# Python executes tool
#   ↓
# PostgreSQL result returned
#   ↓
# Gemma evaluates result
#   ↓
# More tools OR final answer
#
# ==========================================================


# Conservative validation: reject generic assistant introductions, not domain reports.
GENERIC_RESPONSE_MARKERS = (
    "since you haven't specified a particular topic",
    "what would you like to start with",
    "writing & content creation",
    "here are some examples of what i can do for you",
    "i can write short stories",
    "please let me know what you are looking for",
)


def specialist_response_valid(text, agent_name, evidence_available):
    if not text or len(text.strip()) < 80:
        return False
    low = text.lower()
    if any(marker in low for marker in GENERIC_RESPONSE_MARKERS):
        return False
    if evidence_available and not any(
        word in low for word in (
            "finding", "risk", "recommend", "performance", "trend",
            "employee", "revenue", "campaign", "system", "incident", "project", "client", "contract", "delivery", "scope", "allocation",
            "infrastructure", "customer", "workforce", "expense", "budget",
        )
    ):
        return False
    return True


def regenerate_specialist_report(agent_name, original_prompt, evidence, attempts=2):
    """Hybrid tool-free recovery: structured JSON, then plain Markdown.

    No database tools are called during either recovery phase.
    """
    if not evidence:
        return None

    # Summaries first: avoid overwhelming a small local model with raw records.
    compact = {}
    for name, value in evidence.items():
        if isinstance(value, dict):
            selected = {k: val for k, val in value.items()
                        if k in ("summary", "overall", "currency", "attribution_note",
                                 "department_trend", "department_distribution", "channel_performance",
                                 "product_performance", "yearly_performance", "yearly_sales",
                                 "yearly_expenses", "incident_types", "event_types",
                                 "department_budgets", "acquisition_channels", "clients", "leads", "contracts", "projects", "tasks", "employees", "allocations", "open_tasks", "project_finances", "invoices", "expenses")}
            compact[name] = selected or value
        else:
            compact[name] = value
    context = "\n".join(f"{name}: {str(value)[:4800]}" for name, value in compact.items())[:14500]
    common = (
        f"You are {agent_name} for OrgSim AI. Use ONLY the tool evidence. "
        "Never invent company metrics, units, currencies, existing technologies or causes. "
        "Marketing campaign attribution is NOT booked sales. "
        "Attendance overtime is from monthly records, not weekly. "
        "Recommendations are proposals, not existing policies. "
        + validation_instructions()
        + f"\nORIGINAL REQUEST:\n{original_prompt[-3500:]}"
        + f"\nTOOL EVIDENCE:\n{context}"
    )
    feedback = ""
    for attempt in range(attempts):
        try:
            response = chat(
                model=get_model(),
                messages=[{"role": "user", "content": common +
                           "\nReturn one JSON object ONLY, with three arrays of complete sentences: "
                           "findings, risks, recommendations. Include 2 items in each array. "
                           + feedback}],
                format="json", think=False,
                options={"temperature": 0, "num_predict": 1300},
            )
            fields = parse_structured_response(response.message.content)
            issues = structured_report_issues(fields)
            if not issues:
                report = render_structured_report(fields)
                issues = full_report_issues(report, evidence, kind="specialist")
                if not issues:
                    print("[REPORT RECOVERY] Structured report accepted")
                    return report
            print("[STRUCTURED REPORT VALIDATION]", issues)
            feedback = "\nCorrect these problems: " + "; ".join(issues)
        except Exception as exc:
            print(f"[STRUCTURED REPORT RECOVERY ERROR] {exc}")

    # A normal report is preferable to discarding successfully retrieved evidence.
    feedback = ""
    for attempt in range(3):
        try:
            response = chat(
                model=get_model(),
                messages=[{"role": "user", "content": common +
                           "\nWrite a short plain Markdown report, NOT JSON. Use exactly these "
                           "headings: ### Important Findings, ### Risks or Opportunities, "
                           "### Recommended Actions. Under each heading give 2 complete "
                           "bullets. Finish with a full sentence. " + feedback}],
                think=False, options={"temperature": 0, "num_predict": 1250},
            )
            report = (response.message.content or "").strip()
            issues = full_report_issues(report, evidence, kind="specialist")
            if not specialist_response_valid(report, agent_name, True):
                issues.append("Generic or empty specialist response")
            if not issues:
                print("[REPORT RECOVERY] Markdown fallback accepted")
                return report
            print("[MARKDOWN REPORT VALIDATION]", issues)
            feedback = "\nFix these issues: " + "; ".join(issues)
        except Exception as exc:
            print(f"[MARKDOWN REPORT RECOVERY ERROR] {exc}")
    return None


def run_agent(
    agent_name,
    prompt,
    tools,
    on_event=None
):

    # ------------------------------------------------------
    # INITIAL CONVERSATION
    # ------------------------------------------------------

    messages = [
        {
            "role": "user",
            "content": prompt
        }
    ]


    def emit(event_type, **data):
        if on_event is not None:
            on_event(
                {
                    "type": event_type,
                    "agent": agent_name,
                    **data
                }
            )

    emit("agent_started")


    # FUNCTIONALITY: INFINITE-LOOP / MAXIMUM-STEP PROTECTION
    # Maximum number of LLM/tool cycles.
    #
    # This prevents accidental infinite loops.
    max_steps = 10

    step = 0


    # FUNCTIONALITY: EMPTY-RESPONSE RECOVERY TRACKING
    # Count how many times Gemma gives us
    # an empty final response.
    empty_response_attempts = 0

    max_empty_response_attempts = 2


    # FUNCTIONALITY: TOOL-USAGE TRACKING / OBSERVABILITY
    # Keep track of tools used.
    #
    # This is useful for terminal debugging
    # and later logging.
    tools_used = []

    # FUNCTIONALITY: DUPLICATE TOOL-CALL PREVENTION / TOOL RESULT CACHING
    # Cache identical tool calls during one specialist run.
    tool_cache = {}
    evidence_results = {}

    # Successfully completed parameterless data tools are not offered
    # to the LLM again during this specialist invocation.
    completed_data_tools = set()
    repeatable_tools = {"calculator"}
    allowed_tool_names = {tool.__name__ for tool in tools}


    # ------------------------------------------------------
    # AGENT LOOP
    # ------------------------------------------------------

    while step < max_steps:

        step += 1


        print(
            f"\n[{agent_name} STEP {step}]"
        )


        # --------------------------------------------------
        # ASK GEMMA
        # FUNCTIONALITY: LLM-BASED AUTONOMOUS DECISION MAKING
        # Gemma receives the conversation and available tools and decides the next action.
        # --------------------------------------------------

        # Advertise only tools that have not already succeeded.
        # Calculator stays available for new argument combinations.
        active_tools = [
            tool for tool in tools
            if tool.__name__ not in completed_data_tools
        ]

        response = chat(
            model=get_model(),
            messages=messages,
            tools=active_tools,
            think=False,
            options={
                "temperature": 0.1,
                "num_predict": 1200
            }
        )


        # Save Gemma's response so that the next
        # step knows what happened previously.
        messages.append(
            response.message
        )


        # --------------------------------------------------
        # CHECK FOR TOOL CALLS
        # FUNCTIONALITY: AUTONOMOUS TOOL-CALL DETECTION
        # Detects whether the LLM wants to retrieve data or provide a final answer.
        # --------------------------------------------------

        tool_calls = (
            response.message.tool_calls
            or []
        )


        # ==================================================
        # NO TOOL CALL
        # ==================================================

        if not tool_calls:

            # Gemma may return None or an empty string.
            result = (
                response.message.content
                or ""
            ).strip()


            # ----------------------------------------------
            # VALID FINAL RESPONSE
            # ----------------------------------------------

            if result and has_department_evidence(agent_name, tools_used):
                issues = full_report_issues(result, evidence_results, kind="specialist")
                if issues:
                    print(f"[{agent_name} EVIDENCE ISSUES]", issues)
                if issues or not specialist_response_valid(result, agent_name, True):
                    print(f"[{agent_name} INVALID REPORT] Regenerating from tool evidence")
                    emit("report_retry")
                    recovered = regenerate_specialist_report(
                        agent_name, prompt, evidence_results
                    )
                    if recovered:
                        result = recovered
                    else:
                        result = (
                            "Specialist report could not be validated. "
                            "Company data was retrieved, but no reliable analysis was generated."
                        )
                        emit("agent_completed", tools=list(tools_used), fallback=True)
                        return result

            if result:

                # --------------------------------------------------
                # COMPANY-SPECIFIC GROUNDING GATE
                # FUNCTIONALITY: FINAL ANTI-HALLUCINATION / EVIDENCE VALIDATION GATE
                # Blocks company-specific conclusions until own-department evidence has been retrieved.
                # --------------------------------------------------
                #
                # Specialists invoked by the Manager are analyzing
                # the real organization. They are not allowed to
                # produce company-specific findings from general
                # model knowledge or another department's context
                # without first retrieving evidence from at least
                # one of their own department tools.
                #
                if not has_department_evidence(
                    agent_name,
                    tools_used
                ):

                    print(
                        f"\n[{agent_name} GROUNDING REQUIRED]"
                    )
                    emit("grounding_required")

                    messages.append(
                        {
                            "role": "user",
                            "content": (
                                "Before giving a final answer about "
                                "this actual organization, you MUST "
                                "retrieve relevant evidence using at "
                                "least one of your own department data "
                                "tools. Previous departments provide "
                                "context only; they do not substitute "
                                "for evidence from your department. "
                                "Call the minimum relevant tool or tools "
                                "now, then base your final report only "
                                "on supported findings. Do not invent "
                                "metrics, incidents, architecture, "
                                "processes, systems, policies, or trends."
                            )
                        }
                    )

                    continue

                print(
                    f"\n[{agent_name} FINAL RESPONSE]"
                )

                print(result)


                if tools_used:

                    print(
                        "\n[TOOLS USED]"
                    )

                    for tool_name in tools_used:

                        print(
                            "-",
                            tool_name
                        )


                else:

                    print(
                        "\n[TOOLS USED]"
                    )

                    print(
                        "- No tools required"
                    )


                emit(
                    "agent_completed",
                    tools=list(tools_used)
                )
                return result


            # ----------------------------------------------
            # EMPTY RESPONSE
            # FUNCTIONALITY: EMPTY-RESPONSE AUTOMATIC RETRY
            # Gives the model another chance to synthesize existing tool evidence into an answer.
            # ----------------------------------------------

            empty_response_attempts += 1


            print(
                f"\n[{agent_name} WARNING]"
            )

            print(
                "Model returned an empty response."
            )


            if evidence_results and empty_response_attempts == 1:
                recovered = regenerate_specialist_report(agent_name, prompt, evidence_results)
                if recovered:
                    print(f"[{agent_name} FINAL RESPONSE - RECOVERED]")
                    print(recovered)
                    emit("agent_completed", tools=list(tools_used))
                    return recovered

            # Give Gemma another chance to turn the
            # existing tool results into a final answer.
            if (
                empty_response_attempts
                <= max_empty_response_attempts
            ):

                messages.append(
                    {
                        "role": "user",
                        "content": (
                            "You have finished using tools, "
                            "but your previous response was empty. "
                            "Using the user request and all tool "
                            "results already available in this "
                            "conversation, now provide the final "
                            "analysis and practical recommendation. "
                            "Do not repeat raw database records. "
                            "Summarize only the important findings. "
                            "Do not call another tool unless "
                            "additional data is genuinely necessary."
                        )
                    }
                )

                continue


            # ----------------------------------------------
            # EMPTY RESPONSE SAFETY FALLBACK
            # FUNCTIONALITY: GRACEFUL FAILURE / FALLBACK RESPONSE
            # Returns a safe message instead of crashing when the model repeatedly returns no answer.
            # ----------------------------------------------

            fallback = (
                "I retrieved the requested organizational "
                "data, but the specialist model could not "
                "produce a final written analysis. "
                "Please try the request again."
            )


            print(
                f"\n[{agent_name} FALLBACK RESPONSE]"
            )

            print(fallback)


            emit(
                "agent_completed",
                tools=list(tools_used),
                fallback=True
            )
            return fallback


        # ==================================================
        # EXECUTE TOOL CALLS
        # FUNCTIONALITY: TOOL EXECUTION + REAL COMPANY DATA RETRIEVAL
        # Executes the LLM-selected Python tools and obtains organizational evidence.
        # ==================================================

        for tool_call in tool_calls:

            tool_name = (
                tool_call
                .function
                .name
            )


            arguments = (
                tool_call
                .function
                .arguments
                or {}
            )


            print(
                "\n[AGENT SELECTED TOOL]"
            )

            print(tool_name)


            print(
                "[TOOL ARGUMENTS]"
            )

            print(arguments)

            emit(
                "tool_selected",
                tool=tool_name
            )


            # FUNCTIONALITY: TOOL-CALL CACHING / DATABASE QUERY OPTIMIZATION
            # Stable cache key: same tool + same arguments.
            try:
                cache_key = (
                    tool_name,
                    json.dumps(arguments, sort_keys=True, default=str)
                )
            except Exception:
                cache_key = (tool_name, str(arguments))

            if cache_key in tool_cache:
                print("[TOOL CACHE HIT]")
                print(f"{tool_name} result already available.")
                emit(
                    "tool_cached",
                    tool=tool_name
                )

                # Do NOT resend the same large database payload.
                # Tell the model it already has the evidence and
                # force it to either synthesize or choose NEW data.
                messages.append(
                    {
                        "role": "tool",
                        "tool_name": tool_name,
                        "content": (
                            f"{tool_name} was already called with "
                            "the same arguments earlier in this "
                            "analysis. Its result is already present "
                            "in the conversation. Do not request this "
                            "same tool again. Use the existing result "
                            "to produce your final specialist report, "
                            "or call a DIFFERENT tool only if genuinely "
                            "new evidence is still required."
                        )
                    }
                )

                continue

            else:
                # Never execute a tool that was not offered to this agent.
                function = (
                    AVAILABLE_FUNCTIONS.get(tool_name)
                    if tool_name in allowed_tool_names
                    else None
                )

                if function is None:
                    tool_result = {
                        "status": "error",
                        "tool": tool_name,
                        "message": f"Tool not allowed: {tool_name}"
                    }
                elif tool_name in completed_data_tools:
                    # Safety check for stale/batched LLM tool calls.
                    tool_result = {
                        "status": "already_available",
                        "tool": tool_name,
                        "message": "Use the result already in conversation."
                    }
                else:
                    try:
                        tool_result = function(**arguments)
                    except Exception as error:
                        tool_result = {
                            "status": "error",
                            "tool": tool_name,
                            "message": str(error)
                        }

                # A failed tool remains available for a legitimate retry.
                success = not (
                    isinstance(tool_result, dict)
                    and tool_result.get("status") in (
                        "error", "already_available"
                    )
                )
                if success:
                    if tool_name in GROUNDING_TOOLS.get(agent_name, set()):
                        evidence_results[tool_name] = tool_result
                    tools_used.append(tool_name)
                    tool_cache[cache_key] = tool_result
                    if tool_name not in repeatable_tools:
                        completed_data_tools.add(tool_name)
                    emit("tool_completed", tool=tool_name)
                else:
                    emit("tool_failed", tool=tool_name)


            # ----------------------------------------------
            # RETURN TOOL RESULT TO GEMMA
            # FUNCTIONALITY: ITERATIVE EVIDENCE-BASED REASONING
            # Feeds retrieved evidence back to the LLM so it can call more tools or form a final answer.
            # ----------------------------------------------

            messages.append(
                {
                    "role": "tool",
                    "tool_name": tool_name,
                    "content": str(
                        tool_result
                    )
                }
            )


    # ======================================================
    # MAXIMUM STEP SAFETY STOP
    # FUNCTIONALITY: SAFE TERMINATION AFTER MAXIMUM AGENT STEPS
    # ======================================================

    if evidence_results:
        recovered = regenerate_specialist_report(agent_name, prompt, evidence_results)
        if recovered:
            emit("agent_completed", tools=list(tools_used))
            return recovered
    result = (
        "I could not complete the analysis because "
        "the specialist reached the maximum number "
        "of reasoning/tool steps."
    )


    print(
        f"\n[{agent_name} STOPPED]"
    )

    print(result)


    if tools_used:

        print(
            "\n[TOOLS USED BEFORE STOP]"
        )

        for tool_name in tools_used:

            print(
                "-",
                tool_name
            )


    emit(
        "agent_completed",
        tools=list(tools_used),
        stopped=True
    )
    return result


# ==========================================================
# HR AGENT
# FUNCTIONALITY: SPECIALIZED HR ORGANIZATIONAL ANALYSIS AGENT
# ==========================================================


def hr_agent(user_query, on_event=None):

    print(
        "\n"
        + "=" * 50
    )

    print(
        "HR AGENT"
    )

    print(
        "=" * 50
    )


    prompt = f"""
You are the HR Specialist in OrgSim AI.

Your responsibility is to analyze the people and
workforce side of organizational problems.

You handle:

- Employees
- Employee turnover
- Retention
- Hiring
- Attendance
- Workload
- Workplace issues
- Employee performance
- Staffing


AVAILABLE DATA TOOLS:

get_employee_data
- Current workforce
- Department distribution
- Employee performance
- Satisfaction
- Employee tenure

get_turnover_data
- Employee exits
- Exit trends
- Exit reasons
- Department turnover

get_attendance_data
- Attendance
- Absenteeism
- Leave
- Overtime
- Department workload trends

get_hiring_data
- Recruitment
- Hiring trends
- Time to hire
- Candidates
- Offers


IMPORTANT RULES:

GROUNDING REQUIREMENT:
If this request asks you to analyze, assess, compare, diagnose,
recommend from, or make factual claims about THIS company's actual
state or history, you MUST call at least one relevant department
data tool before giving a final answer.

Previous specialists' findings are context, not a substitute for
your own department evidence. You may reference their supported
findings, but do not infer your department's metrics from them.

Never present an assumption, generic best practice, or proposed
solution as an existing company fact. For example, do not claim
that the company uses autoscaling, containers, a particular cloud
architecture, specific security controls, or particular internal
processes unless your tool results actually support that claim.

If the request is purely conceptual and does not ask about the
actual company, tools are optional.

Do not invent units or currency symbols. If a tool returns monetary
values without an explicit currency, report them as monetary values
or use the numeric amount without assigning USD, INR, $, ₹, or any
other currency.

1. Decide yourself which tools are required.

2. Do not call every tool automatically.

2A. Never request the same tool twice with the same arguments in one analysis.
    Once a tool result has been returned, treat that evidence as available
    for the rest of the analysis. Synthesize from it instead of requesting
    the same data again.

3. Use multiple tools when the user's question
   requires multiple HR perspectives.

4. Use company data when the user asks about
   the actual organization.

5. Never invent company data.

6. Base company-specific conclusions only on
   information returned by tools.

7. Do not dump raw database records into the
   final response.

8. Summarize the important trends and explain
   what they mean for management.

9. Clearly separate:
   - findings
   - risks
   - recommended actions

10. Stay within the HR role.


USER REQUEST:

{user_query}
"""


    return run_agent(
        "HR AGENT",
        prompt,
        HR_TOOLS,
        on_event=on_event
    )


# ==========================================================
# FINANCE AGENT
# FUNCTIONALITY: SPECIALIZED FINANCE ORGANIZATIONAL ANALYSIS AGENT
# ==========================================================


def finance_agent(user_query, on_event=None):

    print(
        "\n"
        + "=" * 50
    )

    print(
        "FINANCE AGENT"
    )

    print(
        "=" * 50
    )


    prompt = f"""
You are the Finance Specialist in OrgSim AI.

Your responsibility is to analyze the financial
side of organizational problems.

You handle:

- Revenue
- Expenses
- Profit
- Budgets
- Financial performance
- Financial planning
- Cost analysis


AVAILABLE DATA TOOLS:

get_financial_data
- Revenue
- Cost of goods sold
- Operating expenses
- Gross profit
- Operating result
- Financial trends

get_budget_data
- Company budgets
- Department budgets
- Budget revisions

get_expense_data
- Expense trends
- Department expenses
- Expense categories

calculator
- Addition
- Subtraction
- Multiplication
- Division
- Percentage
- Percentage change


IMPORTANT RULES:

GROUNDING REQUIREMENT:
If this request asks you to analyze, assess, compare, diagnose,
recommend from, or make factual claims about THIS company's actual
state or history, you MUST call at least one relevant department
data tool before giving a final answer.

Previous specialists' findings are context, not a substitute for
your own department evidence. You may reference their supported
findings, but do not infer your department's metrics from them.

Never present an assumption, generic best practice, or proposed
solution as an existing company fact. For example, do not claim
that the company uses autoscaling, containers, a particular cloud
architecture, specific security controls, or particular internal
processes unless your tool results actually support that claim.

If the request is purely conceptual and does not ask about the
actual company, tools are optional.

Do not invent units or currency symbols. If a tool returns monetary
values without an explicit currency, report them as monetary values
or use the numeric amount without assigning USD, INR, $, ₹, or any
other currency.

1. Decide yourself which tools are required.

2. Do not call every tool automatically.

2A. Never request the same tool twice with the same arguments in one analysis.
    Once a tool result has been returned, treat that evidence as available
    for the rest of the analysis. Synthesize from it instead of requesting
    the same data again.

3. Use multiple tools when the financial question
   requires multiple types of data.

4. Use the calculator when additional arithmetic
   is genuinely required.

5. Never invent company financial data.

6. Base company-specific conclusions only on
   tool results.

7. Do not dump raw database records.

8. Summarize important financial trends and
   explain their business meaning.

9. Clearly separate:
   - findings
   - risks
   - recommended actions

10. Stay within the Finance role.


USER REQUEST:

{user_query}
"""


    return run_agent(
        "FINANCE AGENT",
        prompt,
        FINANCE_TOOLS,
        on_event=on_event
    )


# ==========================================================
# MARKETING AGENT
# FUNCTIONALITY: SPECIALIZED MARKETING / CMO ORGANIZATIONAL ANALYSIS AGENT
# ==========================================================


def marketing_agent(user_query, on_event=None):

    print(
        "\n"
        + "=" * 50
    )

    print(
        "CMO / MARKETING AGENT"
    )

    print(
        "=" * 50
    )


    prompt = f"""
You are the Chief Marketing Officer (CMO)
in OrgSim AI.

Your responsibility is to analyze customers,
sales and marketing performance.

You handle:

- Marketing
- Advertising
- Campaigns
- Customers
- Customer acquisition
- Branding
- Market growth
- Sales-related marketing performance


AVAILABLE DATA TOOLS:

get_campaign_data
- Campaign spending
- Impressions
- Clicks
- Conversions
- CTR
- Conversion rate
- ROAS
- Channel performance

get_sales_data
- Smartwatch sales
- Revenue
- Product performance
- Sales channels
- Historical sales trends

get_customer_data
- Customer growth
- Customer segments
- Acquisition channels
- Customer satisfaction

calculator
- Mathematical calculations
- Percentages
- Percentage changes


IMPORTANT RULES:

GROUNDING REQUIREMENT:
If this request asks you to analyze, assess, compare, diagnose,
recommend from, or make factual claims about THIS company's actual
state or history, you MUST call at least one relevant department
data tool before giving a final answer.

Previous specialists' findings are context, not a substitute for
your own department evidence. You may reference their supported
findings, but do not infer your department's metrics from them.

Never present an assumption, generic best practice, or proposed
solution as an existing company fact. For example, do not claim
that the company uses autoscaling, containers, a particular cloud
architecture, specific security controls, or particular internal
processes unless your tool results actually support that claim.

If the request is purely conceptual and does not ask about the
actual company, tools are optional.

Do not invent units or currency symbols. If a tool returns monetary
values without an explicit currency, report them as monetary values
or use the numeric amount without assigning USD, INR, $, ₹, or any
other currency.

1. Decide yourself which tools are required.

2. Do not call every tool automatically.

2A. Never request the same tool twice with the same arguments in one analysis.
    Once a tool result has been returned, treat that evidence as available
    for the rest of the analysis. Synthesize from it instead of requesting
    the same data again.

3. Use multiple tools when the user's question
   requires campaign, sales or customer analysis.

4. Use the calculator only when additional
   calculations are genuinely required.

5. Never invent company marketing,
   sales or customer data.

6. Base company-specific conclusions only
   on tool results.

7. Do not dump raw database records.

8. Explain what the trends mean for
   management and future growth.

9. Clearly separate:
   - findings
   - opportunities/risks
   - recommended actions

10. Stay within the Marketing role.


USER REQUEST:

{user_query}
"""


    return run_agent(
        "MARKETING AGENT",
        prompt,
        MARKETING_TOOLS,
        on_event=on_event
    )


# ==========================================================
# CTO AGENT
# FUNCTIONALITY: SPECIALIZED TECHNOLOGY / CTO ORGANIZATIONAL ANALYSIS AGENT
# ==========================================================


def cto_agent(user_query, on_event=None):

    print(
        "\n"
        + "=" * 50
    )

    print(
        "CTO AGENT"
    )

    print(
        "=" * 50
    )


    prompt = f"""
You are the Chief Technology Officer (CTO)
in OrgSim AI.

Your responsibility is to analyze the
technology side of organizational problems.

You handle:

- Company software
- Servers
- Infrastructure
- System performance
- System failures
- Cybersecurity
- Cloud infrastructure
- Technical architecture


AVAILABLE DATA TOOLS:

get_system_metrics
- CPU usage
- Memory usage
- Response time
- Availability
- Request volume

get_incident_data
- Technical incidents
- Incident severity
- Affected users
- Payment failures
- Incident trends

get_infrastructure_data
- Servers
- Cloud compute
- Storage
- Database usage
- Cloud costs

get_security_data
- Security events
- Event severity
- Unresolved events
- Affected systems


IMPORTANT RULES:

GROUNDING REQUIREMENT:
If this request asks you to analyze, assess, compare, diagnose,
recommend from, or make factual claims about THIS company's actual
state or history, you MUST call at least one relevant department
data tool before giving a final answer.

Previous specialists' findings are context, not a substitute for
your own department evidence. You may reference their supported
findings, but do not infer your department's metrics from them.

Never present an assumption, generic best practice, or proposed
solution as an existing company fact. For example, do not claim
that the company uses autoscaling, containers, a particular cloud
architecture, specific security controls, or particular internal
processes unless your tool results actually support that claim.

If the request is purely conceptual and does not ask about the
actual company, tools are optional.

Do not invent units or currency symbols. If a tool returns monetary
values without an explicit currency, report them as monetary values
or use the numeric amount without assigning USD, INR, $, ₹, or any
other currency.

1. Decide yourself which tools are required.

2. Do not call every tool automatically.

2A. Never request the same tool twice with the same arguments in one analysis.
    Once a tool result has been returned, treat that evidence as available
    for the rest of the analysis. Synthesize from it instead of requesting
    the same data again.

2B. For questions about whether the company's technology can
    support growth or additional demand, normally inspect
    get_system_metrics and get_infrastructure_data. Use
    get_incident_data when reliability or failures matter, and
    get_security_data only when security is relevant.

3. Use multiple tools when the technical problem
   requires multiple sources of evidence.

4. Never invent technical company data.

5. Base company-specific conclusions only
   on tool results.

6. Do not dump raw database records.

7. Identify relationships between system load,
   infrastructure and incidents when supported
   by the available data.

8. Explain the business significance of
   technical findings.

9. Clearly separate:
   - findings
   - risks
   - recommended actions

10. Stay within the CTO role.


USER REQUEST:

{user_query}
"""


    return run_agent(
        "CTO AGENT",
        prompt,
        CTO_TOOLS,
        on_event=on_event
    )

# Phase 3B: reuse the existing LLM/tool loop rather than implementing a new agent engine.
