// node whitebox/smoke.cjs /path/to/WinterPostRC2.html --inspect
const {chromium}=require('playwright-core')
const {pathToFileURL}=require('node:url')
const assert=require('node:assert/strict')
const probe=`// Offline QA harness only. No runtime export control is added to the street.
window.ready=()=>spot.children.length>0
window.streetStats=()=>[view.info.render.calls,view.info.render.triangles,span,visiblePeople.size]
window.clearance=()=>{
 const matrix=new T.Matrix4(),a4=[],body=new T.Box3()
 const groundShadow=0x74756e
 for(const mesh of installed[2].children){
  mesh.geometry.computeBoundingBox()
  for(let i=0;i<mesh.count;i++){
   mesh.getMatrixAt(i,matrix)
   a4.push(mesh.geometry.boundingBox.clone().applyMatrix4(matrix))
  }
 }
 const gaps=[]
 for(const {m,mix,dir} of walkers){
  const z=m.position.z,old=mix.time
  let gap=Infinity
  // Sample a complete pass at 30 Hz and each rig's native stride.
  const duration=40*clip.duration/(1.28*m.scale.x)
  const tmp=new T.Box3()
  for(let frame=0;frame<=duration*30;frame++){
   const t=frame/30
   m.position.z=dir*(40*t/duration-20)
   mix.setTime(t)
   m.updateMatrixWorld(true)
   body.makeEmpty()
   m.traverseVisible(o=>{
    if(!o.isMesh||o.material.color.getHex()===groundShadow)return
    if(!o.geometry.boundingBox)o.geometry.computeBoundingBox()
    body.union(tmp.copy(o.geometry.boundingBox).applyMatrix4(o.matrixWorld))
   })
   for(const b of a4){
    if(body.max.z<b.min.z||body.min.z>b.max.z)continue
    gap=Math.min(gap,Math.max(body.min.x-b.max.x,b.min.x-body.max.x))
   }
  }
  gaps.push(gap)
  m.position.z=z;mix.setTime(old);m.updateMatrixWorld(true)
 }
 return {instances:a4.length,gaps}
}
window.staticGLB=async()=>{
 const model=new T.Group(),tints=new Map(),matrix=new T.Matrix4(),color=new T.Color()
 const skip=new Set([lens,snow,halo,...crowd.map(b=>b.mesh)])
 const counts=[0,0,0]
 street.updateMatrixWorld(true)
 street.traverseVisible(o=>{
  if(!o.isMesh||skip.has(o))return
  const group=installed.indexOf(o.parent)
  if(!o.isInstancedMesh){
   const item=o.clone(false)
   o.matrixWorld.decompose(item.position,item.quaternion,item.scale)
   model.add(item);return
  }
  // r160 exports no per-instance paint. Expand nodes with shared geometry.
  for(let i=0;i<o.count;i++){
   o.getMatrixAt(i,matrix);matrix.premultiply(o.matrixWorld)
   let mat=o.material
   if(o.instanceColor){
    o.getColorAt(i,color)
    const key=mat.uuid+color.getHexString()
    if(!tints.has(key)){
     const copy=mat.clone();copy.color.multiply(color);tints.set(key,copy)
    }
    mat=tints.get(key)
   }
   const item=new T.Mesh(o.geometry,mat)
   if(group>=0){
    item.name=['A1','A2','A4'][group]+'-'+counts[group]++
   }
   matrix.decompose(item.position,item.quaternion,item.scale)
   model.add(item)
  }
 })
 // r160 cannot draw a procedural DataTexture into its channel merger.
 // Preserve the green roughness channel and put unity in blue for metalness.
 const packed=new Map(),copies=new Map(),plain=new Map()
 for(const item of model.children){
  const mat=item.material,map=mat.roughnessMap
  if(!map?.isDataTexture||mat.metalnessMap)continue
  if(!item.geometry.getAttribute('uv')){
   // No UVs on these unwrapped primitives. Bake mean green channel into roughness.
   if(!plain.has(mat)){
    const copy=mat.clone(),pixels=map.image.data
    let sum=0
    for(let i=1;i<pixels.length;i+=4)sum+=pixels[i]
    copy.roughness*=sum*4/(255*pixels.length)
    copy.roughnessMap=null
    plain.set(mat,copy)
   }
   item.material=plain.get(mat);continue
  }
  if(!packed.has(map)){
   const {data,width,height}=map.image
   const rgba=data.slice()
   for(let i=2;i<rgba.length;i+=4)rgba[i]=255
   const tex=new T.DataTexture(rgba,width,height,T.RGBAFormat)
   tex.wrapS=map.wrapS;tex.wrapT=map.wrapT;tex.repeat.copy(map.repeat)
   tex.needsUpdate=true
   packed.set(map,tex)
  }
  if(!copies.has(mat)){
   const copy=mat.clone()
   copy.metalnessMap=copy.roughnessMap=packed.get(map)
   copies.set(mat,copy)
  }
  item.material=copies.get(mat)
 }
 const exporter=new GLTFExporter()
 // r160 writes a non-standard channel field instead of glTF texCoord.
 exporter.register(writer=>({afterParse(){
  for(const mat of writer.json.materials){
   const info=mat.pbrMetallicRoughness?.metallicRoughnessTexture
   if(info&&'channel' in info){info.texCoord=info.channel;delete info.channel}
  }
 }}))
 const buffer=await exporter.parseAsync(model,{binary:true,maxTextureSize:2048})
 const link=document.createElement('a')
 link.href=URL.createObjectURL(new Blob([buffer]))
 link.download='WinterPostRC2.glb';link.click()
 const loaded=await new GLTFLoader().parseAsync(buffer,'')
 const restored=[0,0,0]
 loaded.scene.traverse(o=>{
  if(!o.isMesh)return
  const i=['A1','A2','A4'].indexOf(o.name.slice(0,2))
  if(i>=0)restored[i]++
 })
 return {counts,restored,nodes:model.children.length,bytes:buffer.byteLength}
}
`
;(async()=>{
 const browser=await chromium.launch({args:['--disable-background-networking','--disable-component-update','--disable-crash-reporter','--disable-sync','--no-first-run','--metrics-recording-only','--host-resolver-rules=MAP * ~NOTFOUND','--enable-unsafe-swiftshader']})
 try{
  const page=await browser.newPage({offline:true,serviceWorkers:'block',viewport:{width:860,height:660},reducedMotion:'reduce',hasTouch:true})
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  await page.route(/^https?:/,r=>{errors.push(r.request().url());return r.abort()})

  page.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(-400))})
  const fs=require('node:fs')
  const inspect=process.argv.includes('--inspect')
  const target=process.argv[2]
  if(inspect){
   const build=require('./build.cjs')
   assert.equal(build(),fs.readFileSync(target,'utf8'),'stale bundle')
   await page.setContent(build(probe),{timeout:90000})
   await page.waitForFunction(()=>window.ready?.(),null,{timeout:60000})
   const clearance=await page.evaluate(()=>window.clearance())
   console.log(clearance)
   assert.equal(clearance.instances,157)
   assert.ok(clearance.gaps.every(g=>g>0))
   const [download,report]=await Promise.all([
    page.waitForEvent('download',{timeout:120000}),
    page.evaluate(()=>window.staticGLB())
   ])
   await download.saveAs('WinterPostRC2.glb')
   console.log(report)
   assert.deepEqual(report.counts,report.restored)
   assert.equal(report.counts[2],157)
   assert.ok(report.counts.every(n=>n>0))
  }
  await page.goto(pathToFileURL(target).href+'#sky=night&lit=0&view=10',{timeout:90000})
  await page.setViewportSize({width:390,height:844})
  const index=id=>page.$eval(id,e=>e.selectedIndex)
  assert.equal(await index('#season'),2)
  assert.equal(await index('#shot'),10)
  assert.equal(await page.textContent('#lights'),'点灯')
  await page.click('#lights')
  assert.equal(await page.textContent('#lights'),'熄灯')
  for(const [shot,sky] of [[8,0],[9,1],[3,2]]){
   await page.selectOption('#shot',{index:shot})
   await page.selectOption('#season',{index:sky})
   await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r()))))
   assert.equal(await index('#shot'),shot)
   assert.equal(await index('#season'),sky)
  }
  await page.click('#slice')
  await page.click('#share')
  assert.match(await page.textContent('#note'),/HTML/)
  const settle=()=>page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r()))))
  await page.click('#reset')
  await settle()
  assert.equal(await page.inputValue('#tilt'),'58')
  await page.click('#top')
  await settle()
  assert.equal(await page.inputValue('#tilt'),'90')
  for(const [width,height] of [[390,844],[844,390],[320,568]]){
   await page.setViewportSize({width,height})
   await settle()
   assert.ok(await page.evaluate(()=>{
    const canvas=document.querySelector('canvas')
    const box=canvas.parentElement
    return canvas.clientWidth===box.clientWidth&&canvas.clientHeight===box.clientHeight&&
     document.documentElement.scrollWidth<=innerWidth&&document.documentElement.scrollHeight<=innerHeight+1
   }),'viewport '+width)
  }
  const b=await page.locator('canvas').boundingBox(),x=b.x+b.width/2,y=b.y+b.height/2
  const start=await page.textContent('#lights')
  await page.mouse.move(x,y);await page.mouse.down()
  await page.mouse.move(x+25,y);await page.mouse.move(x,y);await page.mouse.up()
  assert.equal(await page.textContent('#lights'),start)
  await page.touchscreen.tap(x,y)
  await settle()
  assert.notEqual(await page.textContent('#lights'),start)
  assert.deepEqual(errors,[])
  console.log('RC offline smoke passed')
 }finally{await browser.close()}
})()
