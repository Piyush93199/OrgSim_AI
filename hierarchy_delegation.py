"""Phase 4: auditable reporting-chain delegation and non-binding supervisor review."""
from ollama import Client
from config.agent_registry import ROLES, reporting_path

from model_config import get_model


def delegation_chain(role):
    """Return ordered path Central Orchestrator -> reporting chain -> target."""
    return ['CENTRAL_ORCHESTRATOR'] + list(reversed(reporting_path(role)))


def route_task(role, emit):
    chain = delegation_chain(role)
    for source, target in zip(chain, chain[1:]):
        emit('delegation', from_agent=source, to_agent=target)
    return chain


def return_findings(chain, emit):
    for source, target in zip(reversed(chain[1:]), reversed(chain[:-1])):
        emit('report_up', from_agent=source, to_agent=target)


def supervisor_review(role, report, query, emit, client_factory=Client):
    """Direct manager reviews subordinate findings; never grants approvals.

    Returns a review record. Only invokes an LLM when a distinct supervisor exists.
    """
    parent = ROLES[role].reports_to
    if not parent:
        return None
    emit('supervisor_review_started', reviewer=parent, subject=role)
    prompt = (
        f'You are {ROLES[parent].title}, supervising {ROLES[role].title}. '
        'Review the subordinate report for missing evidence, conflicts and next actions. '
        'This is an advisory review ONLY: do not approve contracts, budgets, hiring or changes. '
        'Use only the report; do not invent company data or currency. Distinguish historical records from current conditions. Respond in at most 100 words. '
        f'Original request: {query[:500]}\nSubordinate report:\n{report[:2200]}'
    )
    note = None
    errors = []
    for attempt in range(2):
        try:
            current = prompt if attempt == 0 else (
                f'You are {ROLES[parent].title}. Review {ROLES[role].title} findings. '
                'In 2 short sentences, identify missing evidence and an appropriate next step. '
                'Do not grant approvals or invent currency, records or causal claims.\n' + report[:1000]
            )
            result = client_factory(timeout=40).chat(
                model=get_model(), messages=[{'role':'user','content':current}],
                think=False, options={'temperature':0,'num_predict':240,'num_ctx':4096}
            )
            candidate = (result.message.content or '').strip()
            if len(candidate) < 25:
                raise ValueError('Empty or too short supervisory review')
            note = candidate
            break
        except Exception as exc:
            errors.append(f'{type(exc).__name__}: {exc}')
            print(f'[SUPERVISOR REVIEW RETRY] {parent} reviewing {role}: {errors[-1]}', flush=True)
    if note is None:
        status = 'needs_human_review'
        note = ('Automated supervisor review did not complete. Findings remain unapproved; '
                'a human supervisor must check evidence and outstanding questions.')
    else:
        status = 'reviewed'
    emit('supervisor_review_completed', reviewer=parent, subject=role, status=status, note=note)
    return {'reviewer':parent,'subject':role,'status':status,'note':note,'errors':errors}
