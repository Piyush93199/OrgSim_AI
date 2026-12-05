import time
from datetime import datetime
import streamlit as st
from company_orchestrator import run_company_workflow
from ui.workflow_view import describe, render_live_graph, render_events
from ui.report_view import render as render_report

EXAMPLES = {
    'Sales performance': 'Analyze product sales, sales channels and customer segments using available records.',
    'Workforce assessment': 'Analyze employee turnover, attendance, monthly overtime and recruitment trends.',
    'Financial assessment': 'Review recorded revenue, operating results, departmental budgets and expenses. Do not assume a currency.',
    'Marketing performance': 'Assess campaign spend, conversions and attributed revenue. Distinguish attribution from booked sales.',
    'Technology risks': 'Analyze system performance, infrastructure utilization and security incidents using recorded evidence.'
}


def render(history):
    st.title('Run Analysis')
    st.caption('Live hierarchical multi-agent decision support')
    mode = 'MAIN'
    st.caption('Main dataset: orgsim')
    sample = st.selectbox('Example scenario (optional)', ['Custom'] + list(EXAMPLES))
    if sample != 'Custom' and st.button('Use example'):
        st.session_state['analysis_query'] = EXAMPLES[sample]
    query = st.text_area('Business request', key='analysis_query', height=145, placeholder='Describe an organizational problem...')
    if st.button('Run Organizational Analysis', type='primary', disabled=not query.strip()):
        events=[]
        started=time.perf_counter()
        started_at=datetime.now().astimezone().isoformat(timespec='seconds')
        with st.status('OrgSim agents are working...', expanded=True) as panel:
            live=st.empty()
            def on_event(event):
                events.append(dict(event))
                with live.container():
                    st.caption(f'{len(events)} events recorded · {time.perf_counter()-started:.1f}s elapsed at last update')
                    from ui.workflow_view import render_live_graph
                    render_live_graph(events)
                    with st.expander('Latest execution events', expanded=True):
                        for e in events[-6:]: st.write(describe(e))
            try:
                result = run_company_workflow(query, on_event=on_event)
                if isinstance(result,dict):
                    response = result.get('response') or 'No final response generated.'
                    workflow = result.get('workflow',[])
                    contributions = result.get('contributions',[])
                    stopping_reason = result.get('stopping_reason')
                else:
                    response,workflow,contributions,stopping_reason = str(result or ''),[],[],None
                record={'query':query,'mode':mode,'timestamp':started_at,'duration':round(time.perf_counter()-started,2),'status':'Completed','response':response,'workflow':workflow,'contributions':contributions,'events':events,'stopping_reason':stopping_reason}
                history.append(record)
                st.session_state['latest_record']=record
                panel.update(label='Analysis complete',state='complete',expanded=False)
            except Exception as exc:
                panel.update(label='Analysis failed',state='error',expanded=True)
                st.error('The analysis could not be completed. See technical details below.')
                with st.expander('Technical details'): st.code(f'{type(exc).__name__}: {exc}')
    if st.session_state.get('latest_record'):
        render_report(st.session_state['latest_record'])
