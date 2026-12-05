"""OrgSim command center. Read-only UI, no backend changes."""
from datetime import datetime
import streamlit as st
from config.agent_registry import ROLES
from ui.common import departments


def render(go, history):
    st.title('Command Center')
    st.caption('Organizational Intelligence Platform  ·  ' + datetime.now().strftime('%d %B %Y'))
    depts = {r.department for r in ROLES.values() if r.department != 'Executive Leadership'}
    executives = [r for r in ROLES.values() if r.level == 'executive']
    a, b, c, d = st.columns(4)
    a.metric('Departments', len(depts))
    b.metric('Organizational Agents', len(ROLES))
    c.metric('Executive Agents', len(executives))
    d.metric('Total AI Roles', len(ROLES) + 1)
    st.caption('Main dataset: orgsim. Database tool validation passed; individual Main-dataset model validation is pending.')

    left, right = st.columns([1.4, 1], gap='large')
    with left:
        with st.container(border=True):
            st.subheader('Organization Overview')
            st.markdown('**Central Orchestrator**  →  **CEO**')
            cols = st.columns(3)
            for col, role in zip(cols, ['COO', 'CFO', 'CTO']):
                with col:
                    st.info(ROLES[role].title)
            st.caption('Operational departments: ' + ' · '.join(sorted(depts)))
            if st.button('Explore full organization', width='stretch', key='dash_org'):
                go('AI Organization')
    with right:
        with st.container(border=True):
            st.subheader('Quick Actions')
            if st.button('Run new analysis', type='primary', width='stretch', key='dash_run'):
                go('Run Analysis')
            if st.button('Explore all agents', width='stretch', key='dash_agents'):
                go('Agent Directory')
            if st.button('View workflow history', width='stretch', key='dash_history'):
                go('Workflow History')
            st.caption('Workflow history is stored only for the current Streamlit session.')

    st.subheader('Recent Activity')
    if history:
        latest=history[-1]
        st.caption(f'Latest workflow: {len(latest.get("workflow") or [])} agents · {len(latest.get("events") or [])} recorded events · {latest.get("duration", "—")}s')
    if not history:
        st.info('No analyses recorded in this session. Start a new analysis to populate this section.')
        return
    rows = []
    for item in reversed(history[-8:]):
        workflow = item.get('workflow') or []
        rows.append({
            'Time': str(item.get('timestamp', 'Unknown')),
            'Request': str(item.get('query', ''))[:105],
            'Agents': len(workflow),
            'Status': str(item.get('status', 'Unknown')),
            'Duration (s)': item.get('duration', '—'),
        })
    st.dataframe(rows, width='stretch', hide_index=True)
    if st.button('Open history', key='dash_open_history'):
        go('Workflow History')
