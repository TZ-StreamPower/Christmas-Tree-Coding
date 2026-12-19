// CPU-only integration checks. No WebGL driver, network, device or browser.
const test=require('node:test')
const assert=require('node:assert/strict')
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm')
const T=require(process.env.THREE_CJS||'three')
const read=file=>fs.readFileSync(path.join(__dirname,file),'utf8')
function boot(hash='#sky=night&lit=0&view=10',reduced=true){
 const nodes=new Map(),listeners={},draws=[]
 const noop=()=>{}
 function node(key){
  if(!nodes.has(key))nodes.set(key,{
   classList:{toggle:noop},clientWidth:390,clientHeight:620,
   addEventListener(type,fn){listeners[key+type]=fn},
   click(){return this.onclick()},setPointerCapture:noop,
   getContext(){return {fillRect:noop,fillText:noop,strokeRect:noop,
    getImageData:()=>({data:new Uint8ClampedArray(256*256*4)}),putImageData:noop,
    createLinearGradient:()=>({addColorStop:noop})}}
  })
  return nodes.get(key)
 }
 const document={querySelector:node,querySelectorAll:()=>Array.from({length:5},(_,i)=>node('tab'+i)),
  createElement:node,addEventListener:(k,f)=>listeners[k]=f}
 class Renderer{
  constructor({canvas}){this.domElement=canvas;this.shadowMap={}}
  setPixelRatio(){} setSize(){}
  render(scene,camera){scene.updateMatrixWorld();draws.push(camera)}
 }
 const context=vm.createContext({
  T:{...T,WebGLRenderer:Renderer},document,console,devicePixelRatio:1,innerWidth:390,
  requestAnimationFrame:noop,matchMedia:()=>({matches:reduced}),
  ResizeObserver:class{observe(){}},URLSearchParams,
  location:{hash,href:'https://example.invalid/whitebox/'+hash,protocol:'https:'},
  navigator:{},history:{replaceState(_,__,v){this.hash=v}},
  window:{addEventListener:(k,f)=>listeners[k]=f},
  GLTFLoader:class{load(){}},RoundedBoxGeometry:class extends T.BoxGeometry{},
  furniture:JSON.parse(read('furniture.js').split('export default')[1].trim().replace(/;$/,''))
 })
 for(const name of ['windows','street','kerbside'])
  vm.runInContext(read('../london/addons/'+name+'.js'),context)
 const src=read('index.html').split('<script type="module">')[1].split('</script>')[0].replace(/^import .*$/gm,'')
 vm.runInContext(src,context)
 const run=source=>vm.runInContext(source,context)
 return {node,run,listeners,draws,...context}
}
const app=boot()
function pieces(group){
 const parts=[]
 for(const o of group.children){
  o.geometry.computeBoundingBox()
  for(let i=0;i<o.count;i++){
   const m=new T.Matrix4()
   o.getMatrixAt(i,m)
   const bounds=o.geometry.boundingBox.clone().applyMatrix4(m)
   parts.push({name:o.name,bounds,x:m.elements[12],y:m.elements[13],z:m.elements[14]})
  }
 }
 return parts
}
test('A1: all six displays sit on their plinths in the assembled street',()=>{
 const items=pieces(app.run('installed[0]'))
 assert.equal(items.length,372)
 for(const [x,z] of [[-7.41,-15],[-7.41,9],[-7.41,15],[7.41,-15],[7.41,-9],[7.41,15]]){
  const station=items.filter(o=>Math.abs(o.x-x)<.31&&Math.abs(o.z-z)<1.23)
  assert.equal(station.length,62)
  const bounds=station.reduce((box,p)=>box.union(p.bounds),new T.Box3())
  assert.ok(Math.abs(bounds.min.y-.5)<.002)
  assert.ok(bounds.min.x>=x-.305&&bounds.max.x<=x+.305)
  assert.ok(bounds.min.z>=z-1.23&&bounds.max.z<=z+1.23)
 }
})
test('A2: all stations, curb and road elevations, clear paving and pedestrian lanes',()=>{
 const parts=pieces(app.run('installed[1]'))
 assert.equal(parts.length,156)
 const posts=parts.filter(p=>p.name.endsWith('bollardIron'))
 assert.equal(posts.length,12)
 for(const p of posts){
  assert.ok(Math.abs(p.bounds.min.y-.017)<.0001)
  assert.ok([5,9,14].includes(Math.abs(p.z)))
  assert.ok(4.92-Math.abs(p.x)>.95)
 }
 const obstructions=[]
 const street=app.run('street')
 const apron=street.children.find(o=>o.position.x===-2.51)
 assert.ok(apron)
 obstructions.push(new T.Box3().setFromObject(apron))
 const strip=street.children.find(o=>o.material===app.run('mats.get(0x9e9d96)'))
 assert.ok(strip?.isInstancedMesh)
 obstructions.push(...pieces({children:[strip]}).map(p=>p.bounds))
 assert.equal(parts.filter(p=>p.name.endsWith('grateFrame')).length,12)
 for(const p of parts.filter(p=>p.name.includes('grate'))){
  assert.ok(!obstructions.some(b=>b.intersectsBox(p.bounds)),'grate buried under cart or pavers')
  assert.ok(p.bounds.min.y>=-.1201&&p.bounds.max.y<-.09)
  assert.ok(Math.max(Math.abs(p.bounds.min.x),Math.abs(p.bounds.max.x))<3.4665)
 }
})
test('share state, system cancel, clipboard and offline fallback',async()=>{
 const {node,navigator,history,location}=app
 assert.equal(node('#shot').selectedIndex,10)
 assert.equal(node('#season').selectedIndex,2)
 assert.equal(node('#lights').textContent,'点灯')
 const expected=location.href
 let sent='',copied=''
 navigator.share=async data=>sent=data.url
 navigator.clipboard={writeText:async s=>copied=s}
 await node('#share').click()
 assert.equal(sent,expected)
 navigator.share=async()=>{throw {name:'AbortError'}}
 await node('#share').click()
 assert.equal(copied,'')
 navigator.share=async()=>{throw {name:'NotAllowedError'}}
 await node('#share').click()
 assert.equal(copied,expected)
 copied=''
 delete navigator.share
 await node('#share').click()
 assert.equal(copied,expected)
 assert.equal(history.hash,location.hash)
 navigator.clipboard.writeText=async()=>{throw Error('denied')}
 await node('#share').click()
 assert.match(node('#note').textContent,/地址栏/)
 location.protocol='file:'
 await node('#share').click()
 assert.match(node('#note').textContent,/HTML/)
})
test('pinch, layer restore, pause and resume, lost gestures on background',()=>{
 const {node,run,listeners}=app
 const canvas=node('canvas')
 node('#shot').selectedIndex=3;node('#shot').onchange()
 run('frame(10)')
 const finger=(pointerId,clientX)=>({pointerId,clientX,clientY:100})
 canvas.onpointerdown(finger(1,50));canvas.onpointerdown(finger(2,150))
 canvas.onpointermove(finger(2,250))
 assert.equal(run('zoom'),2)
 listeners.visibilitychange()
 assert.equal(run('fingers.size'),0)
 listeners.pageshow()
 assert.ok(run('dirty'))
 node('#slice').click()
 assert.ok(run('pitch===90&&street.children.filter(o=>o.userData.shell).every(o=>!o.visible)'))
 node('#reset').click()
 assert.ok(run('pitch===58&&zoom===1&&street.children.filter(o=>o.userData.shell).every(o=>o.visible)'))
 assert.ok(run('stop'))
 node('#pause').click();run('frame(50)')
 assert.ok(run('time>0'))
 node('#pause').click()
 const paused=run('time');run('frame(80)');assert.equal(run('time'),paused)
})

test('30 seconds of scene time at 30 Hz per view, without GPU timing',()=>{
 const {node,run}=boot('#sky=night&lit=1&view=0',false)
 assert.equal(node('#shot').selectedIndex,0)
 for(const shot of [0,3]){
  node('#shot').selectedIndex=shot;node('#shot').onchange()
  run('for(let n=1;n<=900;n++)frame(last+1000/30)')
  assert.ok(run('walkers.every(({m})=>Math.abs(m.position.z)<=20)'))
  assert.ok(run('particles.every(Number.isFinite)'))
  assert.ok(run('snow.visible&&lamps.visible'))
 }
 assert.ok(Math.abs(run('time')-60)<.001)
 for(const shot of [0,3,5,8,9,10]){
  node('#shot').selectedIndex=shot;node('#shot').onchange()
  for(const sky of [0,1,2]){
   node('#season').selectedIndex=sky;node('#season').onchange()
   run('frame(last+34)')
   assert.equal(run('snow.visible'),sky===2)
   assert.ok(run('(overhead()?bird:persp).projectionMatrix.elements.every(Number.isFinite)'))
  }
 }
})
test('input bounds and gesture interruption',()=>{
 const {run,node,listeners}=boot('#sky=unknown&lit=1&view=999')
 assert.equal(node('#shot').selectedIndex,3)
 assert.equal(node('#season').selectedIndex,0)
 const canvas=node('canvas')
 const p={pointerId:4,isPrimary:true,clientX:2,clientY:2}
 listeners.canvaspointerdown(p);canvas.onpointerdown(p)
 canvas.onpointercancel(p)
 assert.ok(run('!tap&&!fingers.size'))
 node('#near').click();assert.ok(run('nearCut&&!cut'))
 node('#slice').click();assert.ok(run('cut&&!nearCut'))
})
