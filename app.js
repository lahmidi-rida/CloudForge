const $=id=>document.getElementById(id)
const fmt=x=>x.toLocaleString('en-US'),pct=x=>(x*100).toFixed(2)+'%'
let run,timer=null
function add(parent,tag,text,cls=''){
  const node=document.createElement(tag)
  node.textContent=text;node.className=cls;parent.append(node)
  return node
}
for(const name of Object.keys(experiments))add($('scenario'),'option',name).value=name
for(const r of Object.values(experiments)[0])add($('policy'),'option',r.policy).value=r.policy
function pause(){clearInterval(timer);timer=null;$('play').textContent='Play'}
function chart(){
  const frames=run.frames
  const max=Math.ceil(Math.max(...frames.map(f=>Math.max(f.demand,f.ready*100)))/400)*400
  const X=i=>52+i*584/79,Y=v=>196-v*178/max
  let svg=''
  for(let i=0;i<=4;i++){
    const v=max*i/4,y=Y(v)
    svg+='<path d="M52 '+y+'H636" stroke="#dfe6ed"/><text x="44" y="'+(y+4)+'" text-anchor="end">'+v+'</text>'
  }
  for(const i of [0,10,20,30,40,50,60,70,79])svg+='<text x="'+X(i)+'" y="218" text-anchor="middle">'+i+'</text>'
  for(const f of frames)if(f.lost)svg+='<rect x="'+(X(f.t)-3)+'" y="'+Y(f.lost)+'" width="6" height="'+(196-Y(f.lost))+'" fill="#ed7950"/>'
  for(const [color,get] of [['#2356d6',f=>f.demand],['#008b77',f=>f.ready*100]]){
    const path=frames.map(f=>(f.t?'H'+X(f.t)+'V':'M52 ')+Y(get(f))).join(' ')
    svg+='<path d="'+path+'" fill="none" stroke="'+color+'" stroke-width="2.7"/>'
  }
  $('plot').innerHTML='<g font-family="system-ui" font-size="12" fill="#52667d">'+svg+'</g><path id="marker" stroke="#172441" stroke-dasharray="4 4" stroke-width="2" d="M0 10V200"/>'
}
function draw(){
  const f=run.frames[+$('time').value]
  $('marker').setAttribute('transform','translate('+(52+584*f.t/79)+' 0)')
  $('tick').textContent='Tick '+f.t
  $('reading').textContent=fmt(f.demand)+' requested · '+fmt(f.served)+' served · '+fmt(f.lost)+' dropped'
  $('stable').textContent='Stable '+f.stable+(f.canary==='—'?'':' / testing '+f.canary)
  $('pods').textContent=f.ready+' ready · '+f.pods+' allocated · '+f.target+' targeted'
  $('hosts').replaceChildren()
  f.hosts.forEach((host,i)=>{
    const card=add($('hosts'),'div','',host?'host':'host off')
    add(card,'b','Host '+i+(host?'':' · down'))
    for(let n=0;n<3;n++){
      const p=host?.[n]
      add(card,'div',p?p[0]+' · '+(p[1]?p[2]+' req':'waiting'):host?'Empty':'Offline','slot '+(p?p[1]?'ready':'pending':''))
    }
  })
}
function select(){
  pause()
  const rows=experiments[$('scenario').value]
  run=rows.find(r=>r.policy===$('policy').value)
  $('stats').replaceChildren();$('table').replaceChildren();$('events').replaceChildren()
  for(const [title,value,note] of [['Service rate',pct(run.rate),'full scenario'],['Requests served',fmt(run.served),'of '+fmt(run.demand)],['Dropped',fmt(run.lost),run.shortfall+' ticks with loss'],['Pod-ticks',run.units,'allocated capacity']]){
    const card=add($('stats'),'div','','card')
    add(card,'small',title);add(card,'b',value);add(card,'small',note)
  }
  for(const r of rows){
    const row=add($('table'),'tr','',r===run?'selected':'')
    const cell=add(row,'td','')
    add(cell,'button',r.policy).onclick=()=>{$('policy').value=r.policy;select()}
    for(const v of [fmt(r.served),fmt(r.lost),pct(r.rate),r.units,pct(r.utilization),r.shortfall])add(row,'td',v)
  }
  for(const f of run.frames)for(const e of f.events){
    add($('events'),'button',f.t+' · '+e).onclick=()=>{pause();$('time').value=f.t;draw()}
  }
  chart();draw()
}
$('scenario').onchange=()=>{
  $('time').value=[18,25,48,22][$('scenario').selectedIndex];select()
}
$('policy').onchange=select
$('time').oninput=()=>{pause();draw()}
$('play').onclick=()=>{
  if(timer)return pause()
  if(+$('time').value===79)$('time').value=0
  $('play').textContent='Pause'
  timer=setInterval(()=>{
    $('time').value=+$('time').value+1;draw()
    if(+$('time').value===79)pause()
  },300)
}
$('export').onclick=()=>{
  const keys=['t','demand','served','lost','target','ready','pods','stable','canary','events']
  const rows=run.frames.map(f=>keys.map(k=>k==='events'?f.events.join(' | '):f[k]).join(','))
  const link=document.createElement('a')
  link.href=URL.createObjectURL(new Blob([[keys.join(','),...rows].join('\n')],{type:'text/csv'}))
  link.download=$('scenario').value+'-'+run.policy+'.csv';link.click()
  setTimeout(()=>URL.revokeObjectURL(link.href),1000)
}
select()
if(location.protocol==='http:'||location.protocol==='https:'){
  async function poll(){
    try{
      const r=await (await fetch('/metrics',{cache:'no-store'})).json()
      if(typeof r.total!=='number')throw Error()
      $('status').textContent='Live · '+r.node
      $('work').hidden=false
      $('metrics').textContent=r.total+' completed · '+r.active+' active · '+(r.p95===null?'No samples yet':r.p95+' ms processing p95')+' · '+r.uptime+' s uptime · per process'
    }catch{$('status').textContent='Service unavailable';$('work').hidden=true}
  }
  $('work').onclick=async()=>{
    $('work').disabled=true
    try{
      for(let i=0;i<20;i++)await fetch('/work').then(r=>r.json())
    }catch{$('status').textContent='Request failed'}
    finally{$('work').disabled=false;poll()}
  }
  poll();setInterval(poll,2000)
}
