"""Phase 3C: all organizational roles execute against approved read-only evidence."""

import json

import re

from datetime import date

from decimal import Decimal

from ollama import Client

from config.agent_registry import ROLES

from main_dataset_tools import TOOLS
from evidence_validation import full_report_issues, validation_instructions



from model_config import get_model
PERIOD_RULES = ("Use exact numbers and their labels. Do not compare partial years to full years as growth or decline. "
                "Do not compare lifetime expenses with annual budgets. Do not apply company margins to products. "
                "Counts of affected users are not necessarily unique. Separate event types from affected systems. "
                "Do not call a count a majority unless it exceeds half. State missing evidence explicitly.")

ROLE_TOOLS = {'CEO': ('company', 'finances', 'sales', 'employees'),

 'COO': ('attendance', 'metrics', 'incidents'),

 'CFO': ('finances', 'budgets', 'expenses'),

 'CTO': ('metrics', 'infrastructure', 'incidents', 'security'),

 'FINANCE_MANAGER': ('budgets', 'expenses', 'finances'),

 'FINANCIAL_ANALYST': ('finances', 'sales', 'expenses'),

 'SALES_MANAGER': ('sales', 'products', 'customers'),

 'MARKETING_MANAGER': ('campaigns', 'customers', 'sales'),

 'MARKET_RESEARCH': ('customers', 'products', 'sales', 'campaigns'),

 'HR_MANAGER': ('employees', 'attendance', 'turnover', 'hiring'),

 'DELIVERY_MANAGER': ('attendance', 'metrics', 'incidents'),

 'BUSINESS_ANALYST': ('sales', 'products', 'customers', 'finances'),

 'INFRASTRUCTURE_MANAGER': ('infrastructure', 'metrics', 'incidents'),

 'SECURITY_ANALYST': ('security', 'incidents'),

 'COMPLIANCE_MANAGER': ('security', 'incidents'),

 'CUSTOMER_SUCCESS_MANAGER': ('customers', 'sales', 'incidents')}

assert set(ROLE_TOOLS) == set(ROLES)

LIMITATIONS = {'CTO': 'No architecture inventory or documented capacity thresholds.',

 'MARKET_RESEARCH': 'Internal sales and customer data only; no competitor or '

                    'external market evidence.',

 'HR_MANAGER': 'No skills inventory or project assignments.',

 'DELIVERY_MANAGER': 'No project, task or allocation records; attendance and '

                     'incidents are only operational indicators.',

 'BUSINESS_ANALYST': 'No project requirements or contract records.',

 'INFRASTRUCTURE_MANAGER': 'No documented capacity thresholds or architecture '

                           'inventory.',

 'SECURITY_ANALYST': 'Events are not proof of vulnerabilities or security '

                     'controls.',

 'COMPLIANCE_MANAGER': 'No legal agreements, regulatory obligations or '

                       'compliance audits; security events are only indirect '

                       'evidence.',

 'CUSTOMER_SUCCESS_MANAGER': 'No support tickets, SLA or churn history; '

                             'customer activity is not churn.',

 'SALES_MANAGER': 'No leads or contracts; analyze recorded product sales only.'}



def _serialize(obj):

    if isinstance(obj, (date, Decimal)):

        return str(obj)

    raise TypeError(type(obj).__name__)



def _compact(value, limit=4200):

    # Keep complete JSON fields and disclose omitted rows.

    out = {}

    for key, item in sorted(value.items(), key=lambda pair: (pair[0] not in ("record_period", "period_note", "department_expenses_by_year", "department_budgets", "summary", "overall"),)):

        candidate = item

        if isinstance(item, list):

            candidate = item if len(item) <= 24 else item[:12]

        trial = dict(out, **{key: candidate})

        if len(json.dumps(trial, default=_serialize, ensure_ascii=False)) <= limit - 200:

            out[key] = candidate

    out["context_note"] = "Selected fields and bounded rows per group; not exhaustive."

    return json.dumps(out, default=_serialize, ensure_ascii=False)



def _fallback(role, records, failures):

    """Evidence-only fallback: disclose retrieved fields without fabricating conclusions."""

    lines = ['### Important Findings']

    if records:

        for key, result in records.items():

            groups = [f'{name} ({len(rows)} records)' for name, rows in result.items() if isinstance(rows, list)]

            lines.append(f'- Retrieved {key}: ' + (', '.join(groups) or 'structured evidence available') + '.')

        lines.append('- A validated model interpretation was unavailable; the evidence above is not a feasibility conclusion.')

    else:

        lines.append('- No validated organizational evidence was retrieved for this role.')

    lines += ['### Risks or Opportunities', '- Missing evidence or unavailable interpretation prevents a definitive decision.']

    if role in LIMITATIONS:

        lines.append('- ' + LIMITATIONS[role])

    if failures:

        lines.append('- Data retrieval failures: ' + '; '.join(failures)[:350])

    lines += ['### Recommended Actions', '- Verify the missing company records before making a commitment.', '- Obtain human supervisory review before any approval.']

    return '\n'.join(lines)





def _valid_report(answer):

    required = ('important findings', 'risks or opportunities', 'recommended actions')

    if not answer or len(answer) < 110 or not all(x in answer.lower() for x in required):

        return False

    return not re.search(r'(?i)(?:october 26, 2023|healthy (?:profit )?margin|guaranteed profit|(?:contract value|revenue)\s*(?:minus|less)\s*(?:project )?budget\s*(?:is|equals)\s*(?:profit|margin))', answer)



def execute_company_role(role, query, prior='', on_event=None, evidence_cache=None):

    if role not in ROLES:

        raise ValueError('Unknown organizational role: ' + role)

    def emit(kind, **kw):

        if on_event:

            on_event({'type': kind, 'agent': role, **kw})

    emit('agent_started')

    records, failures = {}, []

    if evidence_cache is None:

        evidence_cache = {}

    for key in ROLE_TOOLS[role]:

        tool_name = TOOLS[key].__name__

        if key in evidence_cache:

            records[key] = evidence_cache[key]

            emit('tool_cached', tool=tool_name)

            continue

        emit('tool_selected', tool=tool_name)

        try:

            result = TOOLS[key]()

            if not isinstance(result, dict) or result.get('status') != 'success':

                raise RuntimeError(str(result)[:200])

            records[key] = result

            evidence_cache[key] = result

            emit('tool_completed', tool=TOOLS[key].__name__)

        except Exception as exc:

            failures.append(f'{key}: {exc}')

            emit('tool_failed', tool=TOOLS[key].__name__)

    if not records:

        report = _fallback(role, records, failures)

        emit('agent_completed', tools=[], fallback=True)

        return report

    role_info = ROLES[role]

    evidence = '\n'.join(f'{key}: {_compact(data)}' for key,data in records.items())

    prompt = f'''You are {role_info.title}, a simulated agent in the organization represented by the Main orgsim dataset.

Analyze ONLY your assigned function. You have read-only access to these verified records.

Today is {date.today().isoformat()}. DO NOT include a report date or memo header.

Do not fabricate metrics, client requirements, market statistics, HR metrics, security findings or technical controls.

Budget is not available cash. Marketing attribution is not booked sales. Monthly attendance overtime is not weekly overtime.

Currency is unspecified: do not use currency symbols or codes. Historical records are not live measurements. User assumptions are not verified facts.

{LIMITATIONS.get(role, 'Report missing data and uncertainty explicitly.')}

Use exactly three headings: ### Important Findings, ### Risks or Opportunities, ### Recommended Actions.

Under each heading write 1-3 concise complete bullets. Make no commitments or approvals.

USER REQUEST: {query[:1200]}

OTHER AGENT CONTEXT (unverified by your tools; use only as context): {prior[:1200]}

YOUR TOOL EVIDENCE:\n{evidence}'''

    report = None

    for attempt in range(2):

        try:

            current_prompt = prompt if attempt == 0 else (

                f'Act as {role_info.title}. Use ONLY the following evidence. '

                'Currency is unspecified; do not assign currency. Marketing attribution is not booked sales. Overtime is monthly, not weekly. '

                f'{LIMITATIONS.get(role, "Report missing data explicitly.")} '

                'Do not invent profit, capacity limits, dates or approvals. '

                'Write three Markdown sections: ### Important Findings, '

                '### Risks or Opportunities, ### Recommended Actions. '

                'Each section needs 2 concise complete bullets.\n'

                f'REQUEST: {query[:500]}\nEVIDENCE: {evidence}')

            current_prompt += "\n" + validation_instructions() + "\n" + PERIOD_RULES
            answer = (Client(timeout=55).chat(

                model=get_model(), messages=[{'role':'user','content':current_prompt}],

                think=False, options={'temperature':0,'num_predict':850,'num_ctx':8192}

            ).message.content or '').strip()

            if full_report_issues(answer, {"currency": "unspecified", "records": records}, kind="specialist") or not _valid_report(answer) or re.search(r'(?i)\b(?:INR|USD|EUR|GBP)\b|[\u20b9$\u20ac\u00a3]', answer):

                raise ValueError('Empty, incomplete or unsupported report')

            report = answer

            break

        except Exception as exc:

            print(f'[ROLE REPORT RETRY {attempt + 1}] {role}: {exc}', flush=True)

    fallback = report is None

    if fallback:

        report = _fallback(role, records, failures)

    emit('agent_completed', tools=[TOOLS[x].__name__ for x in records], fallback=fallback)

    return report

