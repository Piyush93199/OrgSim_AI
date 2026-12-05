"""Session workflow browser with replay and exports."""
import streamlit as st
from ui.report_view import render as render_report
from ui.replay_view import render as render_replay


def render(history):
    st.title('Workflow History')
    st.caption('Session-only records. Refreshing the session or restarting the server may clear them.')
    if not history:
        st.info('No completed workflows in this session. Run an analysis to populate history.')
        return
    left, right = st.columns([3, 2])
    search = left.text_input('Search workflows', placeholder='Query or agent name', key='history_search').lower().strip()
    statuses = sorted({str(item.get('status', 'Unknown')) for item in history})
    status = right.selectbox('Status', ['All'] + statuses, key='history_status')
    indices = []
    for i, item in enumerate(history):
        haystack = str(item.get('query', '')) + ' ' + ' '.join(map(str, item.get('workflow') or []))
        if search and search not in haystack.lower():
            continue
        if status != 'All' and str(item.get('status', 'Unknown')) != status:
            continue
        indices.append(i)
    indices.reverse()
    st.caption(f'{len(indices)} matching workflow(s) · {len(history)} in this session')
    if not indices:
        st.info('No workflows match the selected filters.')
        return
    selected = st.selectbox('Choose workflow', indices,
        format_func=lambda i: f"{history[i].get('timestamp', 'Unknown')} | {str(history[i].get('query', ''))[:85]}",
        key='history_selected')
    record = history[selected]
    st.caption("Recorded dataset mode: " + str(record.get("mode", "Unknown")))
    tab_report, tab_replay = st.tabs(['Management Report', 'Workflow Replay & Export'])
    with tab_report:
        render_report(record)
    with tab_replay:
        render_replay(record, prefix='history')
