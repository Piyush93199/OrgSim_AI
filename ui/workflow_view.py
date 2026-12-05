"""OrgSim UI Upgrade 2: event-grounded workflow graph and timeline.
No backend calls, no fabricated activity. Works with existing event dictionaries.
"""
from collections import OrderedDict
from html import escape
import streamlit as st
from ui.common import title

EVENT_NAMES = {
    'workflow_started':'Workflow started', 'manager_evaluating':'Orchestrator evaluating',
    'manager_decision':'Agent selected', 'delegation':'Delegation',
    'handoff':'Agent handoff', 'agent_started':'Agent started',
    'tool_started':'Tool started', 'tool_called':'Tool started',
    'tool_completed':'Tool completed', 'tool_cached':'Cached evidence reused',
    'tool_failed':'Tool failed', 'agent_completed':'Agent completed',
    'handoff_complete':'Agent returned', 'supervisor_review_started':'Supervisor reviewing',
    'supervisor_review':'Supervisor review', 'report_up':'Upward report',
    'manager_aggregating':'Final synthesis', 'workflow_completed':'Workflow completed',
    'specialist_failed':'Agent failed'
}

def describe(event):
    typ=event.get('type','event')
    parts=[EVENT_NAMES.get(typ,typ.replace('_',' ').title())]
    if event.get('agent'): parts.append(title(str(event['agent'])))
    if event.get('decision'): parts.append(title(str(event['decision'])))
    if event.get('from_agent') and event.get('to_agent'):
        parts.append(f"{title(str(event['from_agent']))} → {title(str(event['to_agent']))}")
    elif event.get('to_agent'): parts.append(title(str(event['to_agent'])))
    if event.get('tool'): parts.append(str(event['tool']))
    if event.get('status'): parts.append(str(event['status']))
    return ' · '.join(parts)

def render_events(events, container=None):
    target=container if container is not None else st
    for index,event in enumerate(events):
        typ=event.get('type','')
        symbol='⚠️' if 'fail' in typ or event.get('status') in ('needs_human_review','error') else '✓' if typ in ('tool_completed','agent_completed','workflow_completed') else '↳'
        target.markdown(f'{index+1}. {symbol} {describe(event)}')

def _summary(events):
    roles=OrderedDict()
    active=None
    done=False
    synthesizing=False
    for e in events:
        typ=e.get('type','')
        role=e.get('agent') or e.get('to_agent') or e.get('decision')
        if typ=='manager_decision' and role and str(role).upper()!='FINAL':
            active=str(role)
            roles.setdefault(active,{'status':'selected','tools':0,'cached':0,'reviews':[]})
        elif typ in ('agent_started','handoff') and role:
            active=str(role)
            roles.setdefault(active,{'status':'running','tools':0,'cached':0,'reviews':[]})['status']='running'
        elif typ in ('tool_started','tool_called','tool_completed','tool_cached'):
            target=e.get('agent') or active
            if target and target in roles:
                if typ=='tool_completed': roles[target]['tools']+=1
                if typ=='tool_cached': roles[target]['cached']+=1
        elif typ in ('agent_completed','handoff_complete'):
            target=e.get('agent') or e.get('from_agent') or active
            if target in roles: roles[target]['status']='completed'
            if target==active: active=None
        elif typ=='specialist_failed':
            target=e.get('agent') or active
            if target in roles: roles[target]['status']='failed'
            if target==active: active=None
        elif typ=='supervisor_review':
            target=e.get('agent') or e.get('subordinate') or e.get('reviewed_agent')
            if target in roles: roles[target]['reviews'].append(str(e.get('status','unknown')))
        elif typ=='manager_aggregating': synthesizing=True
        elif typ=='workflow_completed': done=True
    return roles,active,done,synthesizing

def _svg(events):
    roles,active,done,synthesizing=_summary(events)
    n=len(roles)
    width=940
    height=max(250,170+n*112)
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" role="img" aria-label="OrgSim execution workflow">',
           '<rect width="100%" height="100%" rx="16" fill="#101827"/>',
           '<style>text{font-family:Arial,sans-serif} .label{font-size:16px;fill:#f8fafc;font-weight:600}.sub{font-size:12px;fill:#94a3b8}.line{stroke:#54708e;stroke-width:2;fill:none}</style>']
    def box(y,label,sub,color='#26364d',edge='#48617e'):
        parts.append(f'<rect x="270" y="{y}" width="400" height="70" rx="12" fill="{color}" stroke="{edge}" stroke-width="1.5"/>')
        parts.append(f'<text class="label" x="470" y="{y+29}" text-anchor="middle">{escape(label)}</text>')
        parts.append(f'<text class="sub" x="470" y="{y+50}" text-anchor="middle">{escape(sub)}</text>')
    box(22,'Central Orchestrator','Routes work to organizational agents')
    y=128
    for i,(role,info) in enumerate(roles.items()):
        parts.append(f'<path class="line" d="M470 {y-36} V{y}"/>')
        status=info['status']
        color={'completed':'#133f38','running':'#1c426c','failed':'#522a35','selected':'#2e3c52'}.get(status,'#26364d')
        edge={'completed':'#22c55e','running':'#60a5fa','failed':'#f87171','selected':'#64748b'}.get(status,'#64748b')
        sub=f"{status.upper()}  ·  {info['tools']} tools completed  ·  {info['cached']} cache hits"
        box(y, title(role),sub,color,edge)
        y+=112
    parts.append(f'<path class="line" d="M470 {y-36} V{y}"/>')
    finalstatus='Completed' if done else 'Synthesizing' if synthesizing else 'Awaiting synthesis'
    box(y,'Management synthesis',finalstatus,'#133f38' if done else '#26364d','#22c55e' if done else '#48617e')
    parts.append('</svg>')
    return ''.join(parts)

def render_live_graph(events, key_prefix='workflow'):
    """Read-only SVG derived from observed events, rendered without external packages."""
    roles,active,done,synthesizing=_summary(events)
    a,b,c=st.columns(3)
    a.metric('Agents selected',len(roles))
    b.metric('Completed',sum(v['status']=='completed' for v in roles.values()))
    c.metric('Evidence reused',sum(v['cached'] for v in roles.values()))
    if not events:
        st.info('The workflow graph will appear when the first agent is selected.')
        return
    st.html(_svg(events))
    if active: st.caption('Currently executing: '+title(active))
    elif synthesizing and not done: st.caption('Management synthesis in progress')
    elif done: st.caption('Workflow completed')
    else: st.caption('Waiting for the next workflow event')
