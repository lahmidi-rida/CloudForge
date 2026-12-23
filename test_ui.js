// Exercise the standalone script with minimal DOM stubs.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const html=fs.readFileSync('index.html','utf8')
const ids=new Map()
function element(){
  return {children:[],append(n){this.children.push(n)},replaceChildren(){this.children=[]},
    setAttribute(k,v){this[k]=v}}
}
for(const [,id] of html.matchAll(/ id="([^"]+)"/g))ids.set(id,element())
const el=id=>ids.get(id)
el('scenario').value='Traffic burst'
el('policy').value='Reactive'
el('time').value=18
const context=vm.createContext({document:{getElementById:el,createElement:element},
 location:{protocol:'file:'},clearInterval(){}})
for(const part of html.split('<script>').slice(1))vm.runInContext(part.split('</script>')[0],context)
assert.equal(el('table').children.length,3)
assert.equal(el('hosts').children.length,4)
assert(el('reading').textContent.includes('500 dropped'))
el('policy').value='Scheduled'
el('policy').onchange()
assert(el('reading').textContent.includes('0 dropped'))
el('scenario').value='Failed rollout'
el('scenario').selectedIndex=2
el('scenario').onchange()
assert(el('stable').textContent.includes('testing v3'))
el('events').children.find(n=>n.textContent.includes('rollback')).onclick()
assert.equal(el('stable').textContent,'Stable v2')
console.log('Policy comparison, host cards and rollback replay passed with DOM stubs.')
assert(el('trade').textContent.includes('3,160'))
el('lag').value='0'
el('size').value='100'
el('lag').onchange()
assert(el('trade').textContent.includes('39 extra'))
el('size').value='130'
el('size').onchange()
assert(el('trade').textContent.includes('55 extra'))
el('price').value='0'
el('price').oninput()
assert.equal(el('decision').textContent,'Equal cost')
el('size').value='100'
el('lag').value='6'
el('price').value='2'
el('price').oninput()
assert.equal(el('decision').textContent,'Fallback saves 3,056 units')
assert(el('equilibrium').textContent.includes('60.77'))
el('price').value='61'
el('price').oninput()
assert.equal(el('decision').textContent,'Schedule only saves 12 units')
console.log('Break-even and policy cost comparison passed')
