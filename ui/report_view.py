"""Professional management report viewer; presentation only."""
import html
import re
from datetime import datetime
import streamlit as st
from ui.common import title
from ui.workflow_view import render_events

HEADINGS = {
    'executive summary': 'summary', 'main findings': 'findings',
    'important findings': 'findings', 'key findings': 'findings',
    'key risks': 'risks', 'risks': 'risks',
    'risks or opportunities': 'risks', 'opportunities': 'opportunities',
    'priority actions': 'actions', 'recommended actions': 'actions',
    'recommendations': 'actions', 'next steps': 'actions',
}
LABELS = {'summary':'Executive Summary','findings':'Main Findings',
          'risks':'Key Risks','opportunities':'Opportunities',
          'actions':'Priority Actions'}

def _normalize_heading(line):
    text = line.strip().strip('#').strip().strip('*').strip().rstrip(':').strip()
    return re.sub(r'\s+', ' ', text).lower()

def split_report(raw):
    """Split familiar OrgSim markdown headings without discarding unrecognized content."""
    sections = {k: [] for k in LABELS}
    sections['other'] = []
    current = 'other'
    for line in (raw or '').splitlines():
        heading = HEADINGS.get(_normalize_heading(line))
        if heading and (line.lstrip().startswith('#') or line.strip().endswith(':')
                        or line.strip().startswith('**') or _normalize_heading(line) in HEADINGS):
            current = heading
            continue
        sections[current].append(line)
    return {k:'\n'.join(v).strip() for k,v in sections.items()}

def _review_status(events):
    reviews = [e for e in (events or []) if 'supervisor' in str(e.get('type','')).lower() and
               ('complete' in str(e.get('type','')).lower() or 'result' in str(e.get('type','')).lower())]
    if not reviews:
        return 'Not recorded'
    statuses = [str(e.get('status') or e.get('result') or '').lower() for e in reviews]
    if any('human' in s or 'unavailable' in s or 'fail' in s for s in statuses):
        return 'Follow-up required'
    return f'{len(reviews)} review event(s)'

def _safe_filename(record, extension):
    stamp = str(record.get('timestamp',''))[:10].replace('-','') or 'report'
    return f'orgsim_report_{stamp}.{extension}'

def _html_export(record, sections):
    esc = lambda value: html.escape(str(value or ''))
    blocks = []
    for key, label in LABELS.items():
        content = sections.get(key, '')
        if content:
            blocks.append(f'<section><h2>{esc(label)}</h2><pre>{esc(content)}</pre></section>')
    if sections.get('other'):
        blocks.append(f'<section><h2>Additional Notes</h2><pre>{esc(sections["other"])}</pre></section>')
    if not blocks:
        blocks.append(f'<section><pre>{esc(record.get("response", ""))}</pre></section>')
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<title>OrgSim AI Management Report</title><style>'
            'body{font-family:Arial,sans-serif;background:#f3f6fb;color:#162235;max-width:900px;margin:35px auto;padding:0 20px}'
            'header,section{background:white;padding:24px;margin:16px 0;border-radius:12px;border:1px solid #e0e7f0}'
            'h1{margin:0}h2{color:#1d4ed8;font-size:19px}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;line-height:1.65}'
            '.note{color:#64748b;font-size:13px}</style></head><body><header>'
            '<h1>OrgSim AI — Management Report</h1><p class="note">AI-generated advisory analysis. '
            'No operational approval is implied.</p></header>' + ''.join(blocks) + '</body></html>')

def render(record):
    raw = str(record.get('response') or '')
    sections = split_report(raw)
    fallback = ('synthesis unavailable' in raw.lower() or
                'final synthesis could not be completed' in raw.lower())
    st.subheader('Management Report')
    st.caption('AI-generated advisory analysis · No contract, hiring, payment or operational approval is implied.')
    workflow = list(record.get('workflow') or [])
    contributions = list(record.get('contributions') or [])
    events = list(record.get('events') or [])
    cols = st.columns(4)
    cols[0].metric('Agents involved', len(workflow))
    cols[1].metric('Workflow events', len(events))
    cols[2].metric('Duration', f"{record.get('duration', '—')}s" if record.get('duration') is not None else '—')
    cols[3].metric('Supervisor review', _review_status(events))
    limited = record.get('stopping_reason') == 'execution_limit'
    if fallback:
        st.warning('Final synthesis unavailable. The report contains specialist evidence, not a consolidated decision.')
    elif not raw.strip():
        st.error('No report was returned for this workflow.')
    elif limited:
        st.warning('Report generated, but the agent execution limit was reached. Further review may be needed.')
    else:
        st.success('Management report generated. Findings remain advisory and require human judgment.')
    st.caption('Workflow: ' + (' → '.join(title(x) for x in workflow) if workflow else 'No participating agents'))
    st.caption('Stopping reason: ' + str(record.get('stopping_reason') or 'Not recorded'))
    st.caption('Evidence provenance: values in the user request are not independently verified database facts.')

    tab_summary, tab_findings, tab_risks, tab_actions, tab_agents, tab_audit = st.tabs([
        'Overview', 'Findings', 'Risks & Opportunities', 'Actions', 'Agent Reports', 'Audit Trail'])
    with tab_summary:
        st.markdown('#### Executive Summary')
        if sections['summary']:
            st.markdown(sections['summary'])
        elif fallback:
            st.info('No consolidated executive summary was available.')
        else:
            st.info('No separately labeled executive summary was found. See Full Original Report below.')
        if sections['other'] and not fallback:
            with st.expander('Additional report notes'):
                st.markdown(sections['other'])
    with tab_findings:
        st.markdown('#### Main Findings')
        st.markdown(sections['findings'] or 'No separately labeled findings section. Refer to the full original report.')
    with tab_risks:
        left,right = st.columns(2)
        with left:
            st.markdown('#### Key Risks')
            st.markdown(sections['risks'] or 'No separately labeled risks section.')
        with right:
            st.markdown('#### Opportunities')
            st.markdown(sections['opportunities'] or 'No separately labeled opportunities section.')
    with tab_actions:
        st.markdown('#### Priority Actions')
        st.markdown(sections['actions'] or 'No separately labeled priority actions section.')
        st.info('Recommendations are not approvals. Confirm with authorized personnel before acting.')
    with tab_agents:
        if not contributions:
            st.info('No individual agent contributions were recorded.')
        for item in contributions:
            agent = title(item.get('agent') or item.get('label') or 'Agent')
            report = item.get('report') or item.get('result') or item.get('response') or ''
            with st.expander(agent):
                st.markdown(str(report) if report else 'No individual report available.')
    with tab_audit:
        st.markdown('#### Workflow execution timeline')
        render_events(events)
        st.caption('These events are recorded by the backend. A reporting hop does not imply independent executive approval.')
    with st.expander('Full Original Report'):
        st.markdown(raw or 'No report available.')
    st.markdown('#### Export report')
    left,right = st.columns(2)
    with left:
        st.download_button('Download Markdown', data=raw, file_name=_safe_filename(record,'md'),
                           mime='text/markdown', width='stretch')
    with right:
        st.download_button('Download HTML', data=_html_export(record, sections),
                           file_name=_safe_filename(record,'html'), mime='text/html', width='stretch')
