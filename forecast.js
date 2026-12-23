{
 const cases = /*FORECAST*/
 const el=id=>document.getElementById(id)
 function drawForecast(){
   const run=cases.find(r=>r.offset===Number(el('lag').value)&&r.size===Number(el('size').value))||cases[9]
   const a=run.planned,b=run.guarded
   el('trade').textContent=(a.dropped-b.dropped).toLocaleString('en-US')+' fewer dropped requests · '+(b.units-a.units)+' extra pod-ticks'
   el('counts').textContent='Schedule only: '+a.dropped+' drops / '+a.units+' pod-ticks. With fallback: '+b.dropped+' drops / '+b.units+' pod-ticks.'
   const price=Number(el('price').value??2)
   const cost=r=>r.dropped+price*r.units
   const gap=cost(a)-cost(b)
   const saved=a.dropped-b.dropped,extra=b.units-a.units
   el('priceValue').textContent=price
   el('decision').textContent=gap===0?'Equal cost':(gap>0?'Fallback':'Schedule only')+' saves '+Math.abs(gap).toLocaleString('en-US')+' units'
   el('costs').textContent='Schedule only '+cost(a)+' / Fallback '+cost(b)+' · Simulated cost = drops + price × pod-ticks'
   el('equilibrium').textContent=extra?'Break-even price '+(saved/extra).toFixed(2):'Same capacity cost'
   const line=(key,rows,color)=>'<polyline fill="none" stroke="'+color+'" stroke-width="2.5" points="'+rows.map((r,i)=>(i*10)+','+(198-r[key]*.2)).join(' ')+'"/>'
   el('forecastChart').innerHTML=[0,250,500,750].map(v=>'<path d="M0 '+(198-v*.2)+'h790" stroke="#dce3ec"/><text x="-9" y="'+(203-v*.2)+'" text-anchor="end" fill="#52627c">'+v+'</text>').join('')+
     line('load',a.trace,'#214969')+line('forecast',a.trace,'#9876c7')+
     line('dropped',a.trace,'#d46836')+line('dropped',b.trace,'#08816e')
 }
 el('price').oninput=drawForecast
 el('saveForecast').onclick=()=>{
   const price=Number(el('price').value)
   const csv=['timing_offset,demand_percent,policy,drops,pod_ticks,price,total_cost']
   for(const r of cases)for(const policy of ['planned','guarded']){
     const m=r[policy]
     csv.push([r.offset,r.size,policy,m.dropped,m.units,price,m.dropped+price*m.units].join(','))
   }
   const link=document.createElement('a')
   link.href=URL.createObjectURL(new Blob([csv.join('\n')],{type:'text/csv'}))
   link.download='forecast-costs.csv'
   link.click()
   setTimeout(()=>URL.revokeObjectURL(link.href),1000)
 }
 el('size').onchange=el('lag').onchange=drawForecast
 drawForecast()
}
