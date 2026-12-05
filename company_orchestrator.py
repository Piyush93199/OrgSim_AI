"""OrgSim AI Phase 4: dynamic selection with hierarchical delegation and reviews."""
import re
from ollama import Client
from config.agent_registry import ROLES, reporting_path
from company_agents import execute_company_role
from hierarchy_delegation import route_task, return_findings, supervisor_review
from manager import generate_final_response, build_ui_result
from state import create_state, add_agent_result

from model_config import get_model
MAX_ROLES = 8
SIGNALS = {
 'SALES_MANAGER': ('lead','sales','prospect','new client','proposal','product demand','units sold','sales channel'),
 'BUSINESS_ANALYST': ('requirement','scope','specification','product performance','business performance'),
 'DELIVERY_MANAGER': ('delivery','allocation','capacity','timeline','staffing','operational disruption'),
 'FINANCIAL_ANALYST': ('cost','budget','profit','financial','invoice','expense'),
 'HR_MANAGER': ('employee','recruitment','hiring','retention','workforce','turnover','attendance','overtime'),
 'MARKETING_MANAGER': ('marketing','campaign','promotion'),
 'MARKET_RESEARCH': ('competitor','market research','market demand'),
 'INFRASTRUCTURE_MANAGER': ('server','infrastructure','cloud'),
 'SECURITY_ANALYST': ('security','vulnerability','breach'),
 'COMPLIANCE_MANAGER': ('compliance','legal','regulation'),
 'CUSTOMER_SUCCESS_MANAGER': ('customer support','sla','customer satisfaction'),
 'CTO': ('technology strategy','technical strategy'),
 'COO': ('operations strategy','operational strategy'),
 'CFO': ('financial approval','financial strategy'),
 'CEO': ('ceo','company strategy','strategic decision'),
 'FINANCE_MANAGER': ('finance manager','department budget'),
}


def _choose(query, state):
    used = set(state['agents_called']) | set(state.get('failed_agents', []))
    available = [r for r in ROLES if r not in used]
    if not available:
        return 'FINAL'
    compact = '\n'.join(f"{i['agent']}: {i['result'][:350]}" for i in state['agent_results'])[-2200:]
    prompt = (
        'You are the central orchestrator of an company represented by the Main orgsim dataset. '
        'Select exactly ONE role for the next unresolved issue, or FINAL if sufficient evidence exists. '
        'Use historical product sales, workforce, finance and technology evidence; do not assume project or contract records exist. Do not automatically call all roles. Do not repeat roles. '
        'Choose a role if none has run. Output only one role key or FINAL.\n'
        'AVAILABLE: ' + ', '.join(available) + ', FINAL\n'
        'QUERY: ' + query[:1000] + '\nFINDINGS: ' + compact
    )
    try:
        response = Client(timeout=35).chat(
            model=get_model(), messages=[{'role':'user','content':prompt}],
            think=False, options={'temperature':0,'num_predict':35,'num_ctx':4096}
        )
        words = re.findall(r'[A-Z_]+', (response.message.content or '').upper())
        choice = next((w for w in words if w in available or w == 'FINAL'), None)
        if choice and (choice != 'FINAL' or state['agent_results']):
            return choice
    except Exception as exc:
        print('[ROUTING FALLBACK]', exc, flush=True)
    lower = query.lower()
    for role, keywords in SIGNALS.items():
        if role in available and any(k in lower for k in keywords):
            return role
    return 'FINAL' if state['agent_results'] else ('BUSINESS_ANALYST' if 'BUSINESS_ANALYST' in available else available[0])


# Explicit request coverage is planned before dynamic optional routing.
# A single role may satisfy multiple topics, but requested Finance must not be skipped.
COVERAGE = {
    'sales': (('sales', 'lead', 'prospect', 'client inquiry', 'proposal', 'contract', 'units sold', 'sales channel'), 'SALES_MANAGER'),
    'scope': (('requirements', 'scope', 'specification', 'software development project', 'product performance', 'business performance'), 'BUSINESS_ANALYST'),
    'delivery': (('delivery', 'capacity', 'allocation', 'timeline', 'resource', 'staffing'), 'DELIVERY_MANAGER'),
    'finance': (('finance', 'financial', 'profit', 'cost', 'expense', 'budget', 'invoice'), 'FINANCIAL_ANALYST'),
    'hr': (('human resources', 'hr ', 'recruitment', 'hiring', 'retention', 'workforce', 'employee', 'turnover', 'attendance', 'overtime'), 'HR_MANAGER'),
    'security': (('cybersecurity', 'security', 'vulnerability', 'breach'), 'SECURITY_ANALYST'),
    'legal': (('legal', 'compliance', 'regulation'), 'COMPLIANCE_MANAGER'),
    'support': (('customer support', 'sla', 'customer satisfaction'), 'CUSTOMER_SUCCESS_MANAGER'),
    'marketing': (('marketing', 'campaign'), 'MARKETING_MANAGER'),
    'infrastructure': (('infrastructure', 'server', 'cloud'), 'INFRASTRUCTURE_MANAGER'),
}


def required_roles(query):
    lower = query.lower()
    explicit = [key for key, info in ROLES.items() if re.search(r'(?<!\w)' + re.escape(info.title.lower()) + r'(?!\w)', lower) or re.search(r'(?<!\w)' + re.escape(key.lower()) + r'(?!\w)', lower)]
    return list(dict.fromkeys(explicit + [role for terms, role in COVERAGE.values() if any(term in lower for term in terms)]))


from model_config import locked_workflow

@locked_workflow
def run_company_workflow(user_query, on_event=None):
    def emit(event_type, **data):
        if on_event is not None:
            on_event({'type': event_type, **data})

    state = create_state(user_query)
    required = required_roles(user_query)
    # Cover all explicit areas up to a hard cap, then allow one optional dynamic role.
    max_roles = min(16, max(MAX_ROLES, len(required) + 1))
    state.update(mode='MAIN', max_steps=max_roles, failed_agents=[])
    evidence_cache = {}
    reviews, delegation_history = [], []
    stopping_reason = 'execution_limit'
    emit('workflow_started', model=get_model())

    for _ in range(max_roles):
        emit('manager_evaluating')
        completed = set(state['agents_called']) | set(state['failed_agents'])
        pending = [r for r in required if r not in completed]
        if pending:
            role = pending[0]
            print('[REQUIRED COVERAGE]', role, flush=True)
        else:
            role = _choose(user_query, state)
        if role == 'FINAL':
            stopping_reason = 'manager_final'
            emit('manager_decision', decision='FINAL')
            break
        if role not in ROLES or role in completed:
            print('[INVALID OR DUPLICATE ROLE]', role, flush=True)
            stopping_reason = 'routing_error'
            break
        emit('manager_decision', decision=role)
        chain = route_task(role, emit)
        delegation_history.append(chain)
        context = '\n'.join(f"{x['agent']}: {x['result'][:600]}" for x in state['agent_results'])[-2200:]
        emit('handoff', to_agent=role)
        try:
            report = execute_company_role(role, user_query, context,
                on_event=on_event, evidence_cache=evidence_cache)
        except Exception as exc:
            print('[AGENT ERROR]', role, exc, flush=True)
            report = ''
        emit('handoff_complete', from_agent=role)
        if not report or not report.strip():
            state['failed_agents'].append(role)
            emit('specialist_failed', agent=role)
            return_findings(chain, emit)
            continue
        add_agent_result(state, role, report)
        review = supervisor_review(role, report, user_query, emit)
        if review:
            reviews.append(review)
        return_findings(chain, emit)

    covered = set(state['agents_called'])
    missing = [r for r in required if r not in covered]
    state['stopping_reason'] = stopping_reason
    print('[ORCHESTRATION STOP]', stopping_reason, flush=True)
    emit('manager_aggregating')
    final = (generate_final_response(state) if state['agent_results'] else
             '## Analysis incomplete\n\nNo usable departmental evidence was available.')
    if missing:
        final += '\n\n**Required roles not completed:** ' + ', '.join(missing)
    if state['failed_agents']:
        final += '\n\n**Incomplete analysis:** ' + ', '.join(state['failed_agents'])
    if stopping_reason == 'execution_limit':
        final += '\n\n**Workflow note:** The role limit was reached; further review may be needed.'
    if any(r['status'] != 'reviewed' for r in reviews):
        final += '\n\n**Review note:** Some automated supervisor reviews require human follow-up.'
    final += '\n\n**Authority note:** Agent reviews are advisory; no contract, hiring, payment or operational approval has been granted.'
    state['final_response'] = final
    workflow = list(state['agents_called'])
    print('[WORKFLOW PATH]', ' -> '.join(workflow) + ' -> FINAL', flush=True)
    emit('workflow_completed', workflow=workflow)
    output = build_ui_result(state, final)
    output.update(mode='MAIN', stopping_reason=stopping_reason,
        organizational_paths=[reporting_path(r) for r in workflow],
        delegation_history=delegation_history, supervisor_reviews=reviews,
        required_roles=required, missing_required_roles=missing)
    return output
