# ==========================================================
# ORGSIM AI - SHARED ORGANIZATIONAL STATE
# ==========================================================


# FUNCTIONALITY: SHARED REQUEST STATE INITIALIZATION
# Creates the central state object that stores the original query, specialist results, workflow history, step limits, and final response.
def create_state(user_query):
    """
    Create a fresh state for one OrgSim request.
    """

    return {
        "original_query": user_query,

        # Every completed specialist analysis
        "agent_results": [],

        # Chronological execution history
        "agents_called": [],

        # Number of Manager -> Agent handoffs
        "current_step": 0,

        # Prevent infinite agent loops
        "max_steps": 8,

        # Final management response
        "final_response": None
    }


# FUNCTIONALITY: CROSS-AGENT MEMORY / STATE ACCUMULATION
# Adds each completed specialist analysis to shared state and advances the Manager-Agent handoff counter.
def add_agent_result(
    state,
    agent_name,
    result
):
    """
    Add a specialist's analysis to shared state.
    """

    state["agent_results"].append(
        {
            "agent": agent_name,
            "result": result
        }
    )

    state["agents_called"].append(
        agent_name
    )

    state["current_step"] += 1

    return state


# FUNCTIONALITY: MANAGER CONTEXT FORMATTING
# Transforms accumulated shared state into readable context so the Manager can make the next routing or FINAL decision.
def format_state_for_manager(state):
    """
    Convert current state into readable text
    for the Manager Agent.
    """

    if not state["agent_results"]:

        results_text = (
            "No specialist has been called yet."
        )

    else:

        sections = []

        for index, item in enumerate(
            state["agent_results"],
            start=1
        ):

            sections.append(
                f"""
ANALYSIS {index}

SPECIALIST:
{item["agent"]}

RESULT:
{item["result"]}
"""
            )

        results_text = "\n".join(
            sections
        )


    agents_called = (
        ", ".join(state["agents_called"])
        if state["agents_called"]
        else "None"
    )


    return f"""
ORIGINAL MANAGEMENT QUERY:

{state["original_query"]}


SPECIALISTS CALLED SO FAR:

{agents_called}


CURRENT STEP:

{state["current_step"]}
of maximum {state["max_steps"]}


SPECIALIST FINDINGS SO FAR:

{results_text}
"""