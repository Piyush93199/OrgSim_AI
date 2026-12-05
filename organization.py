"""Interactive organization chart: presentation-only, driven by existing registry."""
import json
import html
import streamlit as st
import streamlit.components.v1 as components
from config.agent_registry import ROLES


def render():
    st.title('AI Organization')
    st.caption('Interactive hierarchy · 16 organizational agents · 9 operational departments')
    try:
        from company_agents import ROLE_TOOLS
    except ImportError:
        ROLE_TOOLS = {}
    nodes = [{
        'id': key, 'name': role.title, 'department': role.department,
        'parent': role.reports_to or 'CENTRAL', 'level': role.level,
        'capabilities': list(role.capabilities),
        'tools': list(ROLE_TOOLS.get(key, ())),
    } for key, role in ROLES.items()]
    nodes.insert(0, {
        'id': 'CENTRAL', 'name': 'Central Orchestrator',
        'department': 'Orchestration', 'parent': None, 'level': 'orchestrator',
        'capabilities': ['Workflow routing', 'Shared state', 'Agent coordination'],
        'tools': [],
    })
    payload = json.dumps(nodes, ensure_ascii=True).replace('<', '\\u003c')
    page = HTML_PAGE.replace('__NODES_JSON__', payload)
    components.html(page, height=830, scrolling=False)
    st.caption('Click any node for details. Chart controls operate within this view; the underlying agent system is unchanged.')


HTML_PAGE = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<style>
:root{color-scheme:dark;font-family:Inter,system-ui,Arial,sans-serif;background:#0b1220;color:#e8f0ff}
*{box-sizing:border-box}body{margin:0;background:#0b1220}button,select,input{font:inherit}
.wrap{display:flex;flex-direction:column;height:810px;gap:10px}
.toolbar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:12px;background:#182437;border:1px solid #34455e;border-radius:12px}
.toolbar input,.toolbar select{background:#101c2e;border:1px solid #425574;border-radius:8px;color:#eaf2ff;padding:9px;min-width:130px}
.toolbar input{flex:1;min-width:160px}.toolbar button,.detail button{border:1px solid #466180;background:#243752;color:#eaf2ff;border-radius:8px;padding:9px 11px;cursor:pointer}
.toolbar button:hover,.detail button:hover{background:#315078}button:focus-visible,input:focus-visible,select:focus-visible{outline:2px solid #65b7ff}
.main{display:grid;grid-template-columns:minmax(0,1fr) 295px;gap:10px;min-height:0;flex:1}
.canvasbox{position:relative;min-width:0;min-height:0;border:1px solid #34455e;background:#0e192a;border-radius:12px;overflow:hidden}
#chart{width:100%;height:100%;touch-action:none;cursor:grab}#chart.dragging{cursor:grabbing}
.detail{background:#182437;border:1px solid #34455e;border-radius:12px;padding:16px;overflow:auto;min-height:0}
.detail h2{font-size:19px;margin:0 0 10px}.detail h3{font-size:12px;text-transform:uppercase;letter-spacing:.07em;color:#93accd;margin:20px 0 8px}
.detail p{font-size:13px;line-height:1.6;color:#d0dcef;overflow-wrap:anywhere}
.tag{display:inline-block;padding:5px 8px;margin:3px 3px 3px 0;border:1px solid #425a79;background:#233650;border-radius:6px;font-size:11px;overflow-wrap:anywhere}
.kv{font-size:12px;color:#b7c7df;line-height:1.6;margin:9px 0}.kv strong{color:#f2f6ff}
.hint{position:absolute;left:12px;bottom:12px;padding:6px 10px;background:#15253add;border:1px solid #405776;border-radius:8px;color:#a7bfdc;font-size:11px;pointer-events:none}
#minimap{position:absolute;right:12px;bottom:12px;width:145px;height:95px;background:#142238ec;border:1px solid #55708e;border-radius:7px;pointer-events:none}
#tooltip{position:absolute;display:none;pointer-events:none;background:#1d314b;border:1px solid #5b8cc3;padding:9px;border-radius:8px;font-size:12px;z-index:3;max-width:230px;box-shadow:0 5px 20px #0008}
.node rect{stroke-width:1.5}.node{cursor:pointer}.node text{pointer-events:none;fill:#f0f6ff}.node:hover rect{stroke:#78caff;stroke-width:2.6}
.edge{fill:none;stroke:#607c9f;stroke-width:1.5}.edge.active{stroke:#42dfba;stroke-width:3.5}
.node.active rect{stroke:#43e0b7;stroke-width:3;filter:drop-shadow(0 0 6px #23d2ad88)}.node.dim{opacity:.2}.edge.dim{opacity:.15}
.legend{display:flex;gap:12px;flex-wrap:wrap;padding:2px 4px;color:#9db2cf;font-size:11px}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:5px}
@media(max-width:700px){.wrap{height:810px}.main{grid-template-columns:1fr;grid-template-rows:470px minmax(0,1fr)}.detail{padding:12px}#minimap{width:110px;height:70px}}
</style></head><body>
<div class="wrap" id="whole">
<div class="toolbar">
<input id="search" aria-label="Search agents" placeholder="Search agents or departments..."/>
<select id="dept" aria-label="Department filter"><option value="">All departments</option></select>
<button id="zin" title="Zoom in">＋</button><button id="zout" title="Zoom out">－</button>
<button id="fit">Fit</button><button id="reset">Reset</button><button id="expand">Expand all</button>
<button id="fullscreen">Full screen</button><button id="svgexport">SVG</button><button id="pngexport">PNG</button>
</div>
<div class="main">
<div class="canvasbox" id="canvasbox"><svg id="chart" role="img" aria-label="Interactive organization chart"></svg><canvas id="minimap" width="290" height="190"></canvas><div class="hint">Click a node · Drag to pan · Scroll to zoom · Double-click to collapse</div><div id="tooltip"></div></div>
<aside class="detail" id="details" aria-live="polite"><h2>Agent Details</h2><p>Select an agent on the chart to inspect its reporting path and permitted tools.</p></aside>
</div>
<div class="legend"><span><i class="dot" style="background:#3578ce"></i>Orchestrator</span><span><i class="dot" style="background:#395b91"></i>Executives</span><span><i class="dot" style="background:#276b76"></i>Managers</span><span><i class="dot" style="background:#584a88"></i>Specialists</span><span>Double-click nodes to expand/collapse branches</span></div>
</div>
<script>
'use strict';
const nodes=__NODES_JSON__;
const byId=new Map(nodes.map(n=>[n.id,n]));
const children=new Map(nodes.map(n=>[n.id,[]]));
for(const n of nodes)if(n.parent&&children.has(n.parent))children.get(n.parent).push(n.id);
const ns='http://www.w3.org/2000/svg', svg=document.getElementById('chart'), box=document.getElementById('canvasbox');
const detail=document.getElementById('details'), tooltip=document.getElementById('tooltip');
const NODE_W=198,NODE_H=66,HGAP=22,VGAP=105,PAD=50;
let selected='CENTRAL', dept='', collapsed=new Set(), pos=new Map(), edges=[], width=1200,height=850;
let view={x:0,y:0,k:1},drag=null,dragMoved=false;
const colors={orchestrator:'#2257a0',executive:'#284770',manager:'#225461',specialist:'#423d69'};
function esc(s){return String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function path(id){const a=[];let cur=id;const seen=new Set();while(cur&&byId.has(cur)&&!seen.has(cur)){seen.add(cur);a.unshift(cur);cur=byId.get(cur).parent;}return a;}
function visible(){const out=[];function walk(id){out.push(id);if(!collapsed.has(id))for(const ch of children.get(id)||[])walk(ch);}walk('CENTRAL');return out;}
function layout(){
 const vis=new Set(visible());pos=new Map();edges=[];
 // A tidy leaf-order tree: every parent centered over visible children.
 let leaf=0;
 function place(id,depth){const kids=(children.get(id)||[]).filter(x=>vis.has(x));let x;if(kids.length){const xs=kids.map(k=>place(k,depth+1));x=(xs[0]+xs[xs.length-1])/2;}else{x=leaf*(NODE_W+HGAP);leaf++;}pos.set(id,{x,y:depth*(NODE_H+VGAP)});return x;}
 place('CENTRAL',0);
 const xs=[...pos.values()].map(p=>p.x),min=Math.min(...xs),max=Math.max(...xs);
 for(const p of pos.values())p.x+=PAD-min;
 width=Math.max(700,max-min+NODE_W+PAD*2);
 height=Math.max(530,Math.max(...[...pos.values()].map(p=>p.y))+NODE_H+PAD*2);
 for(const id of vis){const n=byId.get(id);if(n.parent&&vis.has(n.parent))edges.push([n.parent,id]);}
}
function el(tag,attrs={},text){const e=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);if(text!==undefined)e.textContent=text;return e;}
function splitLabel(name){const words=name.split(' ');if(name.length<=25)return [name];let lines=[''];for(const word of words){let i=lines.length-1;if((lines[i]+' '+word).trim().length>24&&lines[i])lines.push(word);else lines[i]=(lines[i]+' '+word).trim();}return lines.slice(0,3);}
function draw(){layout();svg.replaceChildren();svg.setAttribute('viewBox',`0 0 ${box.clientWidth||900} ${box.clientHeight||600}`);
 const world=el('g',{id:'world',transform:`translate(${view.x} ${view.y}) scale(${view.k})`});svg.appendChild(world);
 const active=new Set(path(selected));const relevant=new Set();if(dept){for(const n of nodes)if(n.department===dept)for(const p of path(n.id))relevant.add(p);}
 for(const [a,b] of edges){const p=pos.get(a),q=pos.get(b);const edge=el('path',{d:`M ${p.x+NODE_W/2} ${p.y+NODE_H} C ${p.x+NODE_W/2} ${(p.y+q.y+NODE_H)/2} ${q.x+NODE_W/2} ${(p.y+q.y+NODE_H)/2} ${q.x+NODE_W/2} ${q.y}`,class:'edge'+(active.has(a)&&active.has(b)?' active':'')+(dept&&!relevant.has(b)?' dim':'')});world.appendChild(edge);}
 for(const [id,p] of pos){const n=byId.get(id);const inDept=!dept||relevant.has(id);const g=el('g',{class:'node'+(active.has(id)?' active':'')+(!inDept?' dim':''),transform:`translate(${p.x} ${p.y})`,tabindex:'0',role:'button','aria-label':n.name+', '+n.department});
 g.appendChild(el('rect',{width:NODE_W,height:NODE_H,rx:10,fill:colors[n.level]||'#284770',stroke:'#6386ac'}));
 const lines=splitLabel(n.name);lines.forEach((line,i)=>g.appendChild(el('text',{x:NODE_W/2,y:23+i*16,'text-anchor':'middle','font-size':lines.length>2?'12':'13','font-weight':'600'},line)));
 g.appendChild(el('text',{x:NODE_W/2,y:55,'text-anchor':'middle','font-size':'10',fill:'#c7d6ec'},n.department.length>25?n.department.slice(0,24)+'…':n.department));
 if((children.get(id)||[]).length){g.appendChild(el('circle',{cx:NODE_W-10,cy:9,r:8,fill:'#11243b',stroke:'#8ba4c5'}));g.appendChild(el('text',{x:NODE_W-10,y:12,'text-anchor':'middle','font-size':'12'},collapsed.has(id)?'+':'−'));}
 g.addEventListener('click',()=>{if(dragMoved)return;select(id)});g.addEventListener('dblclick',e=>{e.stopPropagation();toggle(id)});
 g.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();select(id)}});
 g.addEventListener('pointerenter',e=>{tooltip.style.display='block';tooltip.innerHTML=`<b>${esc(n.name)}</b><div>${esc(n.department)}</div><div>Reports to: ${esc(n.parent?byId.get(n.parent)?.name:'None')}</div>`});
 g.addEventListener('pointermove',e=>{const r=box.getBoundingClientRect();tooltip.style.left=Math.min(e.clientX-r.left+12,r.width-240)+'px';tooltip.style.top=Math.max(8,e.clientY-r.top-62)+'px'});
 g.addEventListener('pointerleave',()=>tooltip.style.display='none');world.appendChild(g);
 }
 drawMini();}
function select(id){if(!byId.has(id))return;selected=id;const n=byId.get(id);for(const p of path(id))collapsed.delete(p);draw();
 const chain=path(id).map(k=>byId.get(k).name).join(' → ');
 detail.innerHTML=`<h2>${esc(n.name)}</h2><span class="tag">${esc(n.level)}</span><span class="tag">${esc(n.department)}</span><div class="kv"><strong>Supervisor:</strong> ${esc(n.parent?byId.get(n.parent)?.name:'None')}</div><h3>Reporting path</h3><p>${esc(chain)}</p><h3>Responsibilities / capabilities</h3>${n.capabilities.length?n.capabilities.map(x=>`<span class="tag">${esc(x.replaceAll('_',' '))}</span>`).join(''):'<p>Not specified</p>'}<h3>Permitted tools</h3>${n.tools.length?n.tools.map(x=>`<span class="tag">${esc(x)}</span>`).join(''):'<p>No tools assigned in registry</p>'}<h3>Validation</h3><p>Included in the previously completed 16-agent validation run; this does not indicate live availability.</p><button id="focusnode">Center selected agent</button>`;
 document.getElementById('focusnode').onclick=()=>center(id);
}
function toggle(id){if(!(children.get(id)||[]).length)return;collapsed.has(id)?collapsed.delete(id):collapsed.add(id);draw();fit();}
function fit(){const w=box.clientWidth||900,h=box.clientHeight||600;view.k=Math.min(1.25,Math.max(.18,Math.min((w-42)/width,(h-42)/height)));view.x=(w-width*view.k)/2;view.y=(h-height*view.k)/2;draw();}
function center(id){const p=pos.get(id);if(!p)return;view.x=box.clientWidth/2-(p.x+NODE_W/2)*view.k;view.y=box.clientHeight/2-(p.y+NODE_H/2)*view.k;draw();}
function zoom(f,cx=box.clientWidth/2,cy=box.clientHeight/2){const k=Math.max(.16,Math.min(3,view.k*f));view.x=cx-(cx-view.x)*(k/view.k);view.y=cy-(cy-view.y)*(k/view.k);view.k=k;draw();}
function drawMini(){const c=document.getElementById('minimap'),ctx=c.getContext('2d');ctx.clearRect(0,0,c.width,c.height);const k=Math.min((c.width-15)/width,(c.height-15)/height);for(const [id,p] of pos){ctx.fillStyle=id===selected?'#43e0b7':'#6b93c6';ctx.fillRect(7+p.x*k,7+p.y*k,Math.max(3,NODE_W*k),Math.max(2,NODE_H*k));}const x=(-view.x/view.k)*k+7,y=(-view.y/view.k)*k+7;ctx.strokeStyle='#e7f4ff';ctx.lineWidth=2;ctx.strokeRect(x,y,box.clientWidth/view.k*k,box.clientHeight/view.k*k);}
function download(name,data,type){const blob=new Blob([data],{type});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
function svgFile(){const copy=svg.cloneNode(true);copy.setAttribute('xmlns',ns);copy.setAttribute('width',width);copy.setAttribute('height',height);copy.setAttribute('viewBox',`0 0 ${width} ${height}`);const g=copy.querySelector('#world');if(g)g.setAttribute('transform','');const style=document.createElementNS(ns,'style');style.textContent='.edge{fill:none;stroke:#607c9f;stroke-width:1.5}.edge.active{stroke:#42dfba;stroke-width:3.5}.node text{fill:#f0f6ff;font-family:Arial,sans-serif}.node.active rect{stroke:#43e0b7;stroke-width:3}.node.dim,.edge.dim{opacity:.2}';copy.insertBefore(style,copy.firstChild);return new XMLSerializer().serializeToString(copy);}
function exportPNG(){const source=svgFile();const blob=new Blob([source],{type:'image/svg+xml;charset=utf-8'});const url=URL.createObjectURL(blob);const img=new Image();img.onload=()=>{const c=document.createElement('canvas');const scale=Math.min(2,6000/Math.max(width,height));c.width=Math.round(width*scale);c.height=Math.round(height*scale);const ctx=c.getContext('2d');ctx.fillStyle='#0e192a';ctx.fillRect(0,0,c.width,c.height);ctx.scale(scale,scale);ctx.drawImage(img,0,0);c.toBlob(b=>{if(b)download('orgsim-organization.png',b,'image/png');URL.revokeObjectURL(url)},'image/png')};img.onerror=()=>{URL.revokeObjectURL(url);alert('PNG export failed. Try SVG export.')};img.src=url;}
document.getElementById('zin').onclick=()=>zoom(1.25);document.getElementById('zout').onclick=()=>zoom(.8);document.getElementById('fit').onclick=fit;
document.getElementById('reset').onclick=()=>{collapsed.clear();dept='';document.getElementById('dept').value='';document.getElementById('search').value='';selected='CENTRAL';select('CENTRAL');fit()};
document.getElementById('expand').onclick=()=>{collapsed.clear();draw();fit()};
document.getElementById('fullscreen').onclick=()=>{if(!document.fullscreenElement){document.getElementById('whole').requestFullscreen?.().catch(()=>alert('Fullscreen is restricted by the browser.'))}else document.exitFullscreen?.()};
document.getElementById('svgexport').onclick=()=>download('orgsim-organization.svg',svgFile(),'image/svg+xml');document.getElementById('pngexport').onclick=exportPNG;
const departments=[...new Set(nodes.filter(n=>n.id!=='CENTRAL'&&n.department!=='Executive Leadership').map(n=>n.department))].sort();
const ds=document.getElementById('dept');for(const d of departments){const o=document.createElement('option');o.value=d;o.textContent=d;ds.appendChild(o)}
ds.onchange=()=>{dept=ds.value;const match=nodes.find(n=>n.department===dept);if(match){selected=match.id;for(const p of path(selected))collapsed.delete(p);select(selected);center(selected)}else{select(selected);fit()}};
const search=document.getElementById('search');search.addEventListener('keydown',e=>{if(e.key==='Enter'){const q=search.value.trim().toLowerCase();const n=nodes.find(n=>n.name.toLowerCase().includes(q)||n.id.toLowerCase().includes(q));if(n){select(n.id);center(n.id)}else if(q)alert('No matching agent found.')}});
search.addEventListener('input',()=>{const q=search.value.trim().toLowerCase();if(q.length>=3){const n=nodes.find(n=>n.name.toLowerCase().includes(q)||n.id.toLowerCase().includes(q));if(n){select(n.id);center(n.id)}}});
svg.addEventListener('wheel',e=>{e.preventDefault();const r=box.getBoundingClientRect();zoom(e.deltaY<0?1.12:.89,e.clientX-r.left,e.clientY-r.top)},{passive:false});
svg.addEventListener('pointerdown',e=>{if(e.button!==0)return;drag={x:e.clientX,y:e.clientY,vx:view.x,vy:view.y};dragMoved=false;svg.setPointerCapture(e.pointerId);svg.classList.add('dragging')});
svg.addEventListener('pointermove',e=>{if(!drag)return;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(Math.abs(dx)+Math.abs(dy)>5)dragMoved=true;view.x=drag.vx+dx;view.y=drag.vy+dy;draw()});
svg.addEventListener('pointerup',()=>{drag=null;svg.classList.remove('dragging');setTimeout(()=>dragMoved=false,0)});
svg.addEventListener('pointercancel',()=>{drag=null;svg.classList.remove('dragging')});
const ro=new ResizeObserver(()=>fit());ro.observe(box);
select('CENTRAL');fit();
</script></body></html>'''
