"""Read-only playback of captured OrgSim workflow events."""
import csv
import io
import json
from datetime import datetime
import streamlit as st
from ui.workflow_view import describe, render_live_graph, render_events


def _safe(value):
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if isinstance(value, dict):
        return {str(k): _safe(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [_safe(v) for v in value]
    return str(value)


def export_json(record):
    """Export an exact snapshot of the recorded workflow, without credentials."""
    fields = ('timestamp', 'query', 'mode', 'duration', 'status', 'response',
              'workflow', 'contributions', 'events', 'stopping_reason')
    data = {key: _safe(record.get(key)) for key in fields}
    return json.dumps(data, indent=2, ensure_ascii=False)


def export_csv(record):
    stream = io.StringIO(newline='')
    writer = csv.writer(stream)
    writer.writerow(['step', 'event_type', 'description', 'agent', 'from_agent',
                     'to_agent', 'tool', 'status'])
    for i, event in enumerate(record.get('events') or [], 1):
        writer.writerow([i, event.get('type', ''), describe(event),
                         event.get('agent', ''), event.get('from_agent', ''),
                         event.get('to_agent', ''), event.get('tool', ''),
                         event.get('status', '')])
    return stream.getvalue()


def render(record, prefix='history'):
    events = list(record.get('events') or [])
    st.subheader('Workflow Replay')
    st.caption('Replay uses recorded events only. It does not execute agents, tools or database queries.')
    if not events:
        st.info('No execution events were recorded for this workflow.')
        return
    identity = str(record.get('timestamp', '')) + '|' + str(record.get('query', ''))
    key = prefix + '_replay_step'
    identity_key = prefix + '_replay_identity'
    if st.session_state.get(identity_key) != identity:
        st.session_state[identity_key] = identity
        st.session_state[key] = 0
    st.session_state[key] = max(0, min(int(st.session_state.get(key, 0)), len(events)))
    if st.session_state.get(prefix+'_slider_identity') != identity:
        st.session_state[prefix+'_slider_identity'] = identity
        st.session_state[prefix+'_slider'] = 0
    a, b, c, d = st.columns(4)
    if a.button('Start', key=prefix+'_start', width='stretch'):
        st.session_state[prefix+'_slider'] = 0
    if b.button('Previous', key=prefix+'_prev', width='stretch',
                disabled=st.session_state.get(prefix+'_slider', 0) == 0):
        st.session_state[prefix+'_slider'] = max(0, st.session_state.get(prefix+'_slider', 0)-1)
    if c.button('Next', key=prefix+'_next', width='stretch',
                disabled=st.session_state.get(prefix+'_slider', 0) >= len(events)):
        st.session_state[prefix+'_slider'] = min(len(events), st.session_state.get(prefix+'_slider', 0)+1)
    if d.button('End', key=prefix+'_end', width='stretch'):
        st.session_state[prefix+'_slider'] = len(events)
    # Button actions are applied before the slider is instantiated.
    step = st.slider('Replay position', 0, len(events),
                     key=prefix+'_slider')
    shown = events[:step]
    st.progress(len(shown) / len(events), text=f'{len(shown)} / {len(events)} events')
    if shown:
        with st.container(border=True):
            st.markdown('**Current event**')
            st.info(f'Step {step}: ' + describe(shown[-1]))
    render_live_graph(shown, key_prefix=prefix)
    with st.expander('Events replayed so far', expanded=False):
        render_events(shown)
    st.divider()
    st.subheader('Export Workflow')
    filename = ''.join(ch if ch.isalnum() else '_' for ch in
                       str(record.get('timestamp', 'workflow')))[:35]
    x, y = st.columns(2)
    x.download_button('Download workflow JSON', export_json(record),
                      file_name=f'orgsim_{filename}.json', mime='application/json',
                      width='stretch', key=prefix+'_json')
    y.download_button('Download event CSV', export_csv(record),
                      file_name=f'orgsim_{filename}_events.csv', mime='text/csv',
                      width='stretch', key=prefix+'_csv')
