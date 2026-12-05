"""Interactive organizational explorer for OrgSim AI 2.0.
Uses registry metadata; no backend mutation or LLM requests.
"""
import html
import json
from collections import defaultdict

import streamlit as st
import streamlit.components.v1 as components

from config.agent_registry import ROLES, reporting_path
from company_agents import ROLE_TOOLS


def _department_groups():
    groups = defaultdict(list)
    for key, role in ROLES.items():
        groups[role.department].append((key, role))
    return dict(groups)


def _diagram(selected, department, expanded):
    nodes = []
    nodes.append({'id': 'ORCHESTRATOR', 'title': 'Central Orchestrator', 'department': 'Coordination', 'parent': None, 'level': 'orchestrator'})
    for key, role in ROLES.items():
        nodes.append({'id': key, 'title': role.title, 'department': role.department, 'parent': role.reports_to or 'ORCHESTRATOR', 'level': role.level})
    # This component is a read-only diagram; selection is driven by Streamlit widgets.
    payload = json.dumps({'nodes': nodes, 'selected': selected, 'department': department, 'expanded': expanded}).replace('</', '<\\/')
    return '''<!doctype html><html><head><meta charset="utf-8"><style>
    html,body{margin:0;background:#0e1728;color:#e8f0fc;font-family:Inter,system-ui,Arial,sans-serif;overflow:hidden}
    .toolbar{display:flex;align-items:center;gap:8px;padding:12px 14px;border-bottom:1px solid #273a56;background:#132039}
    button{background:#223653;color:#e5efff;border:1px solid #3a5476;border-radius:8px;padding:7px 11px;cursor:pointer;font-weight:600}
    button:hover{background:#2e4b74}.hint{margin-left:auto;font-size:12px;color:#94a9c6}
    #viewport{width:100%;height:620px;overflow:hidden;touch-action:none;cursor:grab;position:relative}
    #viewport:active{cursor:grabbing}svg{width:100%;height:100%;display:block}
    .node rect{stroke:#426184;stroke-width:1.4;fill:#1d304c;rx:12}
    .node text{fill:#f0f6ff;font-size:13px;font-weight:600;pointer-events:none}
    .node .sub{font-size:10px;font-weight:400;fill:#a9bcd4}
    .node.executive rect{fill:#203d65;stroke:#6085b7}
    .node.orchestrator rect{fill:#2458a4;stroke:#7fb2ff}
    .node.selected rect{stroke:#52d4b6;stroke-width:3;filter:drop-shadow(0 0 5px #227d70)}
    .node.dim{opacity:.28}.edge{stroke:#557395;stroke-width:1.6;fill:none}.edge.active{stroke:#49cbb1;stroke-width:3}
    .edge.dim{opacity:.18}
    </style></head><body>
    <div class="toolbar"><button id="plus">+ Zoom</button><button id="minus">− Zoom</button><button id="reset">Reset</button><span class="hint">Drag to pan · Scroll to zoom · Select agents in the panel below</span></div>
    <div id="viewport"><svg id="svg" xmlns="http://www.w3.org/2000/svg"><g id="camera"></g></svg></div>
    <script>
    const DATA = __PAYLOAD__;
    const svg=document.getElementById('svg'), camera=document.getElementById('camera'), view=document.getElementById('viewport');
    const byId=Object.fromEntries(DATA.nodes.map(n=>[n.id,n]));
    const children={};for(const n of DATA.nodes){(children[n.parent]??=[]).push(n.id)}
    const visible=new Set(['ORCHESTRATOR']);
    function include(id){visible.add(id);if(DATA.expanded || id==='ORCHESTRATOR' || id==='CEO' || ['COO','CFO','CTO'].includes(id)){
      for(const ch of children[id]||[])include(ch);
    }}include('ORCHESTRATOR');
    if(!DATA.expanded){for(const n of DATA.nodes){if(n.id===DATA.selected || (DATA.department!=='All departments' && n.department===DATA.department)){
      let cur=n.id;while(cur && byId[cur]){visible.add(cur);cur=byId[cur].parent}
    }}}
    const shown=DATA.nodes.filter(n=>visible.has(n.id));
    const depths={ORCHESTRATOR:0};for(let pass=0;pass<8;pass++)for(const n of shown){if(n.parent && depths[n.parent]!==undefined)depths[n.id]=depths[n.parent]+1}
    const levels={};for(const n of shown)(levels[depths[n.id]??0]??=[]).push(n);
    const maxWidth=Math.max(980,...Object.values(levels).map(a=>a.length*224+80));
    const H=Math.max(600,Object.keys(levels).length*124+90);
    const positions={};for(const [d,arr] of Object.entries(levels))arr.forEach((n,i)=>{positions[n.id]={x:maxWidth/2+(i-(arr.length-1)/2)*224,y:65+Number(d)*124}});
    const selectedPath=new Set();let cur=DATA.selected;while(cur&&byId[cur]){selectedPath.add(cur);cur=byId[cur].parent}
    const ns='http://www.w3.org/2000/svg';
    function element(tag,attrs,parent){const e=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs||{}))e.setAttribute(k,v);(parent||camera).appendChild(e);return e}
    for(const n of shown){if(!n.parent || !positions[n.parent])continue;const a=positions[n.parent],b=positions[n.id];const active=selectedPath.has(n.id)&&selectedPath.has(n.parent);
      element('path',{d:`M ${a.x} ${a.y+27} C ${a.x} ${a.y+68},${b.x} ${b.y-68},${b.x} ${b.y-27}`,class:'edge '+(active?'active':DATA.department!=='All departments' && n.department!==DATA.department?'dim':'')});}
    for(const n of shown){const p=positions[n.id];if(!p)continue;const relevant=DATA.department==='All departments'||n.department===DATA.department||selectedPath.has(n.id);
      const g=element('g',{class:'node '+n.level+(n.id===DATA.selected?' selected':'')+(!relevant?' dim':''),transform:`translate(${p.x},${p.y})`});
      element('rect',{x:-98,y:-28,width:196,height:56},g);
      const title=element('text',{'text-anchor':'middle',y:-4},g);title.textContent=n.title.length>26?n.title.slice(0,24)+'…':n.title;
      const sub=element('text',{'text-anchor':'middle',y:15,class:'sub'},g);sub.textContent=n.department.length>29?n.department.slice(0,27)+'…':n.department;
      const tip=element('title',{},g);tip.textContent=n.title+' — '+n.department;
    }
    let scale=1,tx=0,ty=0,drag=false,px=0,py=0;
    function render(){camera.setAttribute('transform',`translate(${tx} ${ty}) scale(${scale})`)}
    function fit(){const w=view.clientWidth,h=view.clientHeight;scale=Math.min(1.05,(w-50)/maxWidth,(h-30)/H);tx=(w-maxWidth*scale)/2;ty=20;render()}
    function zoom(f,cx=view.clientWidth/2,cy=view.clientHeight/2){const next=Math.max(.2,Math.min(3,scale*f));tx=cx-(cx-tx)*next/scale;ty=cy-(cy-ty)*next/scale;scale=next;render()}
    document.getElementById('plus').onclick=()=>zoom(1.25);document.getElementById('minus').onclick=()=>zoom(.8);document.getElementById('reset').onclick=fit;
    view.addEventListener('wheel',e=>{e.preventDefault();const r=view.getBoundingClientRect();zoom(e.deltaY<0?1.12:.89,e.clientX-r.left,e.clientY-r.top)},{passive:false});
    view.addEventListener('pointerdown',e=>{drag=true;px=e.clientX;py=e.clientY;view.setPointerCapture(e.pointerId)});
    view.addEventListener('pointermove',e=>{if(!drag)return;tx+=e.clientX-px;ty+=e.clientY-py;px=e.clientX;py=e.clientY;render()});
    view.addEventListener('pointerup',()=>drag=false);view.addEventListener('pointercancel',()=>drag=false);
    new ResizeObserver(fit).observe(view);fit();
    </script></body></html>'''.replace('__PAYLOAD__',payload)


def render():
    st.title('AI Organization')
    st.caption('Select any agent card to inspect its reporting path. The zoomable diagram below is an optional overview.')
    groups = _department_groups()
    operational = [d for d in groups if d != 'Executive Leadership']
    a,b,c,d=st.columns(4)
    a.metric('Departments',len(operational))
    b.metric('Organizational agents',len(ROLES))
    c.metric('Executives',len(groups.get('Executive Leadership',[])))
    d.metric('Central orchestrators',1)

    # The hierarchy cards are the primary selection interface.
    # Preserve the current selection across Streamlit reruns.
    if st.session_state.get('org_selected') not in ROLES:
        st.session_state['org_selected'] = next(iter(ROLES))
    selected = st.session_state['org_selected']
    department = 'All departments'  # Used by the existing chart renderer.
    expanded = st.toggle('Expand all branches', value=True, key='org_expanded')

    with st.expander('Clickable Organizational Hierarchy', expanded=False):
        st.markdown('### Clickable organizational hierarchy')
        st.caption('Click an agent card to select it. Highlighted reporting chains are derived from the registry.')
        active_path=set(reporting_path(selected))
        if st.button('Central Orchestrator', width='stretch', key='org_card_orchestrator'):
            st.info('The Central Orchestrator coordinates organizational workflows.')
        by_parent=defaultdict(list)
        for agent_key,agent in ROLES.items():
            by_parent[agent.reports_to].append(agent_key)
        def draw_branch(parent, depth=0):
            children=by_parent.get(parent,[])
            if not children or depth>6:
                return
            cols=st.columns(min(3,len(children)))
            for i,key in enumerate(children):
                role_item=ROLES[key]
                if department!='All departments' and role_item.department!=department and key not in active_path:
                    continue
                label=('● ' if key==selected else '◆ ' if key in active_path else '')+role_item.title
                with cols[i%len(cols)]:
                    st.button(label, key='org_card_'+key, width='stretch',
                              type='primary' if key==selected else 'secondary',
                              help=f'{role_item.department} · Reports to {role_item.reports_to or "Orchestrator"}',
                              on_click=lambda target=key: st.session_state.update(org_selected=target))
            if expanded or depth<2:
                for key in children:
                    draw_branch(key,depth+1)
        draw_branch(None)
        with st.expander('Zoomable overview (mouse wheel to zoom, drag to pan)',expanded=False):
            components.html(_diagram(selected,department,expanded),height=675,scrolling=False)

    selected=st.session_state['org_selected']
    role=ROLES[selected]
    st.subheader('Selected agent')
    left,right=st.columns([2,1])
    with left:
        st.markdown(f'### {role.title}')
        st.write('**Department:**',role.department)
        st.write('**Organizational level:**',role.level.title())
        st.write('**Direct supervisor:**',ROLES[role.reports_to].title if role.reports_to else 'Central Orchestrator')
        st.write('**Capabilities:**',', '.join(role.capabilities) if role.capabilities else 'Not specified')
        st.write('**Permitted tools:**',', '.join(ROLE_TOOLS.get(selected,())) or 'None configured')
    with right:
        path=list(reversed(reporting_path(selected)))
        st.markdown('**Reporting path**')
        st.code('Central Orchestrator\n  ↓\n'+'\n  ↓\n'.join(ROLES[key].title for key in path),language=None)
    st.divider()
    st.subheader('Departments and agents')
    for dept,members in groups.items():
        with st.expander(f'{dept} — {len(members)} agents'):
            for key,item in members:
                supervisor=ROLES[item.reports_to].title if item.reports_to else 'Central Orchestrator'
                st.markdown(f'**{item.title}** · {item.level.title()} · Reports to {supervisor}')
