"""OrgSim AI 2.0 enterprise dashboard entrypoint (presentation layer only)."""

import streamlit as st
from model_config import display_model

from ui.styles import apply_styles

from ui import dashboard, organization, agent_directory, analysis, history, settings



st.set_page_config(page_title='OrgSim AI 2.0', page_icon='🏢', layout='wide', initial_sidebar_state='expanded')

apply_styles()

PAGES = ['Command Center', 'AI Organization', 'Agent Directory', 'Run Analysis', 'Workflow History', 'Database Explorer', 'Settings']

if 'page' not in st.session_state: st.session_state.page='Command Center'

if 'workflow_history' not in st.session_state: st.session_state.workflow_history=[]



def go(page):

    st.session_state.page=page

    st.rerun()



with st.sidebar:

    st.title('🔷 OrgSim AI')

    st.caption('Organizational Intelligence Platform')

    st.divider()

    for page in PAGES:

        if st.button(page, width='stretch', type='primary' if st.session_state.page==page else 'secondary', key='nav_'+page):

            go(page)

    st.divider()

    st.caption('Model: ' + display_model())

    st.caption('Database: orgsim')

    st.caption('16 organizational agents · 9 departments')



page=st.session_state.page

if page=='Command Center': dashboard.render(go,st.session_state.workflow_history)

elif page=='AI Organization': organization.render()

elif page=='Agent Directory': agent_directory.render()

elif page=='Run Analysis': analysis.render(st.session_state.workflow_history)

elif page=='Workflow History': history.render(st.session_state.workflow_history)

elif page == 'Database Explorer':

    from ui.database_explorer import render as render_database

    render_database()



elif page == 'Settings':

    settings.render()