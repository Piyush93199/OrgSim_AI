"""Searchable, filterable registry-based agent directory."""
import streamlit as st
from config.agent_registry import ROLES
from company_agents import ROLE_TOOLS
from ui.common import path_text, title


def render():
    st.title('Agent Directory')
    st.caption('Explore validated organizational roles, supervisors, capabilities and allowed tools.')
    depts = sorted({r.department for r in ROLES.values() if r.department != 'Executive Leadership'})
    a, b, c = st.columns(3)
    a.metric('Organizational Agents', len(ROLES))
    b.metric('Operational Departments', len(depts))
    c.metric('Executives', sum(r.level == 'executive' for r in ROLES.values()))

    search = st.text_input('Search agents', placeholder='Search by role, department, capability or tool', key='dir_search')
    c1, c2, c3 = st.columns([2, 1, 1])
    with c1:
        department = st.selectbox('Department', ['All departments'] + ['Executive Leadership'] + depts, key='dir_dept')
    with c2:
        level = st.selectbox('Organizational level', ['All levels', 'Executive', 'Manager', 'Specialist'], key='dir_level')
    with c3:
        order = st.selectbox('Sort by', ['Department', 'Agent name', 'Level'], key='dir_sort')

    matches = []
    for key, role in ROLES.items():
        tools = ROLE_TOOLS.get(key, ())
        haystack = ' '.join([key, role.title, role.department, *role.capabilities, *tools]).lower()
        if search.strip().lower() not in haystack:
            continue
        if department != 'All departments' and role.department != department:
            continue
        if level != 'All levels' and role.level.lower() != level.lower():
            continue
        matches.append((key, role, tools))
    if order == 'Agent name':
        matches.sort(key=lambda item: item[1].title.lower())
    elif order == 'Level':
        priority = {'executive': 0, 'manager': 1, 'specialist': 2}
        matches.sort(key=lambda item: (priority.get(item[1].level, 3), item[1].title))
    else:
        matches.sort(key=lambda item: (item[1].department, item[1].title))
    st.caption(f'Showing {len(matches)} of {len(ROLES)} agents')
    if not matches:
        st.info('No agents match these filters. Try a broader search.')
        return

    for start in range(0, len(matches), 2):
        columns = st.columns(2, gap='medium')
        for column, item in zip(columns, matches[start:start+2]):
            key, role, tools = item
            with column:
                with st.container(border=True):
                    st.markdown(f'#### {role.title}')
                    st.caption(f'{role.department}  ·  {role.level.title()}')
                    st.write('**Supervisor:**', title(role.reports_to) if role.reports_to else 'Central Orchestrator')
                    st.caption('Main dataset tools assigned; individual Main-dataset model validation is pending.')
                    with st.expander('View role details', expanded=False):
                        st.write('**Reporting path**')
                        st.code(path_text(key), language=None)
                        st.write('**Capabilities**')
                        st.write(', '.join(role.capabilities) if role.capabilities else 'Not specified')
                        st.write('**Permitted tools**')
                        st.write(', '.join(tools) if tools else 'No tools assigned')
                        st.write('**Registry ID:**', key)
