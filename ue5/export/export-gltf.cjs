// Winter Post → glTF 2.0 for Unreal Engine 5.
// Boots whitebox/index.html in Node with the same CPU harness as whitebox/release.test.cjs,
// so the exported geometry, colours and proportions are the production scene itself.
// No browser, GPU or network. Run from the repository root:
//   npm install --no-save --package-lock=false three@0.160.0
//   node ue5/export/export-gltf.cjs [--out ue5/assets] [--detail-ref origin/claude/oxford-detail]
// All files share one world origin (metres, Y up). Importing them at the origin rebuilds the street.
'use strict'
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm')
const crypto=require('node:crypto'),{execFileSync}=require('node:child_process')
const T=require(process.env.THREE_CJS||'three')
if(T.REVISION!=='160')throw Error('Use three@0.160.0, found r'+T.REVISION)

const root=path.join(__dirname,'../..'),folder=path.join(root,'whitebox')
const arg=(k,d)=>{const i=process.argv.indexOf(k);return i>0?process.argv[i+1]:d}
const out=path.resolve(arg('--out',path.join(root,'ue5/assets')))
const detailRef=arg('--detail-ref','origin/claude/oxford-detail')
fs.mkdirSync(out,{recursive:true})

// ---------- Scene boot (same stubs as the release tests) ----------
const harness=fs.readFileSync(path.join(folder,'release.test.cjs'),'utf8').split('const app=boot()')[0]
const source=fs.readFileSync(path.join(folder,'index.html'),'utf8')
// The release tests stub RoundedBoxGeometry. Exports need the real r160 add-on (rounded postman parts).
function roundedBox(){
 const file=path.join(path.dirname(require.resolve(process.env.THREE_CJS||'three')),'../examples/jsm/geometries/RoundedBoxGeometry.js')
 const code=fs.readFileSync(file,'utf8').replace(/^import[\s\S]*?from 'three';/m,'const {BoxGeometry,Vector3}=T;').replace(/^export .*$/m,'')
 return new Function('T',code+'\nreturn RoundedBoxGeometry')(T)
}
const STUB='RoundedBoxGeometry:class extends T.BoxGeometry{}'
if(!harness.includes(STUB))throw Error('Harness changed in whitebox/release.test.cjs')
// Keep the source object list on each batched InstancedMesh, so categories survive batching.
const BATCH='batch.userData.shell=items[0].userData.shell;'
if(!source.includes(BATCH))throw Error('Street batching changed in whitebox/index.html')
// Tag every object with the generator that created it. Outermost call wins.
const TAGS=`
const __tag=(name,f)=>function(...a){const n=street.children.length,r=f.apply(this,a)
 for(let i=n;i<street.children.length;i++)street.children[i].userData.category=name;return r}
oxford=__tag('Oxford',oxford);landmark=__tag('Landmark',landmark);frontage=__tag('Frontage',frontage)
furnish=__tag('Furniture',furnish)
`
// entry 'london()' runs the whole page. Any other entry stops the script there, as compare/extract.cjs does.
function boot(entry){
 if(!/\nlondon\(\)\s*\n/.test(source))throw Error('Scene entry changed in whitebox/index.html')
 const tagged=source.replace(BATCH,BATCH+'batch.userData.categories=items.map(o=>o.userData.category);')
 const scene=entry==='london()'?tagged.replace(/\nlondon\(\)\s*\n/,'\n'+TAGS+entry+'\n')
  :tagged.replace(/\nlondon\(\)\s*\n[\s\S]*/,'\n'+TAGS+entry+'\n</script>')
 const read=file=>file==='index.html'?scene:fs.readFileSync(path.join(folder,file),'utf8')
 const make=vm.runInNewContext(harness.slice(harness.indexOf('function boot')).replace(STUB,'RoundedBoxGeometry')+'\nboot',
  {T,vm,read,console,URLSearchParams,RoundedBoxGeometry:roundedBox()})
 return make('#sky=day&lit=0&view=3',true)
}

// ---------- Minimal glTF 2.0 writer with shared meshes ----------
class Writer{
 constructor(generator){
  this.doc={asset:{version:'2.0',generator},scene:0,scenes:[{nodes:[]}],nodes:[],meshes:[],materials:[],
   accessors:[],bufferViews:[],buffers:[]}
  this.chunks=[];this.offset=0;this.prims=new Map();this.mats=new Map();this.meshes=new Map()
  this.stats={nodes:0,triangles:0,uniqueTriangles:0,baked:0}
  this.extensions=new Set()
 }
 view(typed,target){
  const raw=Buffer.from(typed.buffer,typed.byteOffset,typed.byteLength)
  const v=this.doc.bufferViews.push({buffer:0,byteOffset:this.offset,byteLength:raw.length,...(target?{target}:{})})-1
  this.chunks.push(raw,Buffer.alloc((-raw.length)&3));this.offset+=(raw.length+3)&~3
  return v
 }
 accessor(typed,type,componentType,target,bounds){
  const size={SCALAR:1,VEC2:2,VEC3:3}[type],acc={bufferView:this.view(typed,target),componentType,count:typed.length/size,type}
  if(bounds){
   acc.min=[Infinity,Infinity,Infinity];acc.max=[-Infinity,-Infinity,-Infinity]
   for(let i=0;i<typed.length;i++){const k=i%3;acc.min[k]=Math.min(acc.min[k],typed[i]);acc.max[k]=Math.max(acc.max[k],typed[i])}
  }
  return this.doc.accessors.push(acc)-1
 }
 // Geometry → primitive attributes. Optional matrix bakes a transform into the vertices.
 primitive(geometry,bake){
  const key=geometry.uuid+(bake?bake.elements.join():'')
  if(this.prims.has(key))return this.prims.get(key)
  let g=geometry.clone()
  for(const k of Object.keys(g.attributes))if(!['position','normal','uv'].includes(k))g.deleteAttribute(k)
  if(!g.attributes.normal)g.computeVertexNormals()
  if(bake){
   g.applyMatrix4(bake)
   if(bake.determinant()<0){
    if(!g.index)g.setIndex(Array.from({length:g.attributes.position.count},(_,i)=>i))
    const ix=g.index.array.slice()
    for(let i=0;i<ix.length;i+=3){const t=ix[i+1];ix[i+1]=ix[i+2];ix[i+2]=t}
    g.setIndex(new T.BufferAttribute(ix,1))
   }
  }
  const pos=new Float32Array(g.attributes.position.array),nor=new Float32Array(g.attributes.normal.array)
  // Lathe poles and degenerate faces can leave zero normals, which glTF rejects.
  for(let i=0;i<nor.length;i+=3){
   const l=Math.hypot(nor[i],nor[i+1],nor[i+2])
   if(!(l>1e-8)){nor[i]=0;nor[i+1]=1;nor[i+2]=0}else{nor[i]/=l;nor[i+1]/=l;nor[i+2]/=l}
  }
  const count=pos.length/3
  const attributes={POSITION:this.accessor(pos,'VEC3',5126,34962,true),NORMAL:this.accessor(nor,'VEC3',5126,34962)}
  if(g.attributes.uv&&g.attributes.uv.itemSize===2)attributes.TEXCOORD_0=this.accessor(new Float32Array(g.attributes.uv.array),'VEC2',5126,34962)
  const idx=g.index?g.index.array:Uint32Array.from({length:count},(_,i)=>i)
  const indices=this.accessor(count<65536?Uint16Array.from(idx):Uint32Array.from(idx),'SCALAR',count<65536?5123:5125,34963)
  const p={attributes,indices,triangles:idx.length/3}
  this.stats.uniqueTriangles+=p.triangles
  this.prims.set(key,p);return p
 }
 material(name,m,color,emissive){
  const opaque=!(m.transparent&&m.opacity<1)
  const def={name,pbrMetallicRoughness:{baseColorFactor:[color.r,color.g,color.b,opaque?1:m.opacity],
   metallicFactor:m.metalness??0,roughnessFactor:m.roughness??1}}
  if(!opaque)def.alphaMode='BLEND'
  if(m.side===T.DoubleSide)def.doubleSided=true
  if(emissive){
   const peak=Math.max(emissive.r,emissive.g,emissive.b)
   if(peak>0){
    const s=Math.max(1,peak)
    def.emissiveFactor=[emissive.r/s,emissive.g/s,emissive.b/s]
    if(s>1){def.extensions={KHR_materials_emissive_strength:{emissiveStrength:s}};this.extensions.add('KHR_materials_emissive_strength')}
   }
  }
  const key=JSON.stringify(def)
  if(!this.mats.has(key))this.mats.set(key,this.doc.materials.push(def)-1)
  return this.mats.get(key)
 }
 group(name,parent){
  const n=this.doc.nodes.push({name,children:[]})-1
  if(parent==null)this.doc.scenes[0].nodes.push(n);else this.doc.nodes[parent].children.push(n)
  return n
 }
 // Place one geometry with a world matrix. TRS matrices stay shared; shear or mirroring is baked.
 place(parent,name,geometry,matrix,material){
  const p=new T.Vector3(),q=new T.Quaternion(),s=new T.Vector3()
  matrix.decompose(p,q,s)
  const clean=new T.Matrix4().compose(p,q,s)
  const sheared=clean.elements.some((v,i)=>Math.abs(v-matrix.elements[i])>1e-5*(1+Math.abs(v)))
  const bake=(sheared||matrix.determinant()<=0)?matrix:null
  if(bake)this.stats.baked++
  const prim=this.primitive(geometry,bake)
  const meshKey=prim.indices+'/'+material
  if(!this.meshes.has(meshKey))this.meshes.set(meshKey,this.doc.meshes.push({name,primitives:[{attributes:prim.attributes,indices:prim.indices,material}]})-1)
  const node={name,mesh:this.meshes.get(meshKey)}
  if(!bake){
   const t=p.toArray(),r=q.toArray(),k=s.toArray()
   if(t.some(v=>v))node.translation=t
   if(Math.abs(r[3])<1-1e-9)node.rotation=r
   if(k.some(v=>Math.abs(v-1)>1e-9))node.scale=k
  }
  this.doc.nodes[parent].children.push(this.doc.nodes.push(node)-1)
  this.stats.nodes++;this.stats.triangles+=prim.triangles
 }
 glb(){
  this.doc.buffers=[{byteLength:this.offset}]
  if(this.extensions.size)this.doc.extensionsUsed=[...this.extensions]
  for(const n of this.doc.nodes)if(n.children&&!n.children.length)delete n.children
  const bin=Buffer.concat(this.chunks)
  const json=Buffer.from(JSON.stringify(this.doc)),pj=Buffer.concat([json,Buffer.alloc((-json.length)&3,32)])
  const u32=(...a)=>Buffer.from(new Uint32Array(a).buffer)
  return Buffer.concat([u32(0x46546c67,2,12+8+pj.length+8+bin.length),u32(pj.length,0x4e4f534a),pj,u32(bin.length,0x004e4942),bin])
 }
}

// ---------- Scene → glTF ----------
const hex=c=>c.getHexString()
// Material names follow the source colour keys in whitebox/index.html, so lighting presets can find them.
function namer(app){
 const names=new Map()
 for(const [k,m] of app.run('mats'))if(m&&!names.has(m))names.set(m,typeof k==='number'?'WP_'+k.toString(16).padStart(6,'0'):'WP_'+String(k).replace(/[^\w-]/g,'_'))
 return m=>names.get(m)
}
// Visit every visible mesh under obj with its world matrix and effective colour.
function visit(obj,fn,skip){
 obj.updateMatrixWorld(true)
 obj.traverseVisible(o=>{
  if(skip&&skip(o))return
  if(!(o.isMesh)||o.isPoints)return
  const m=o.material
  if(!m||!(m.isMeshStandardMaterial||m.isMeshBasicMaterial))return
  if(o.isInstancedMesh){
   const im=new T.Matrix4(),tint=new T.Color()
   for(let i=0;i<o.count;i++){
    o.getMatrixAt(i,im)
    const c=m.color.clone()
    if(o.instanceColor){o.getColorAt(i,tint);c.multiply(tint)}
    fn(o,new T.Matrix4().multiplyMatrices(o.matrixWorld,im),c,i)
   }
  }else fn(o,o.matrixWorld.clone(),m.color.clone(),-1)
 })
}
function categoryOf(o,stop,i=-1){
 if(i>=0&&o.userData.categories)return o.userData.categories[i]||'Streetscape'
 for(let p=o;p&&p!==stop;p=p.parent)if(p.userData.category)return p.userData.category
 return 'Streetscape'
}
function emissiveOf(m){
 if(m.isMeshBasicMaterial)return m.color.clone().multiplyScalar(4)
 return m.emissive?m.emissive.clone().multiplyScalar(m.emissiveIntensity??1):null
}

function exportStreet(app,file,{only}={}){
 const opt=k=>{try{return app.run(k)}catch{return null}}
 const street=app.run('street'),installed=opt('installed')||[],name=namer(app)
 const lamps=opt('lamps')||new T.Group(),crowd=(opt('crowd')||[]).map(c=>c.mesh)
 const w=new Writer('Winter Post UE5 exporter / three r160')
 const top=w.group(path.basename(file,'.glb'))
 const groups=new Map(),need=k=>{if(!groups.has(k))groups.set(k,w.group(k,top));return groups.get(k)}
 const addonName=['Addon_ShopWindows','Addon_Kerb','Addon_Kerbside']
 for(const [i,g] of installed.entries())g.userData.category=addonName[i]
 lamps.userData.category='TreeLights';lamps.visible=true
 const skip=o=>o===lamps&&only==='none'||crowd.includes(o)||o.material&&o.material.isShaderMaterial
 // Baseline daytime look with emissive cleared. Night and dusk values live in lighting-presets.json.
 const keepEmissive=o=>o===lamps||/ember/i.test(o.material.name||'')||o.material.emissive&&o.material.emissiveIntensity>1
 visit(street,(o,matrix,color,i)=>{
  const cat=o.userData.claude?'Oxford_Detail_'+o.userData.claude:categoryOf(o,street,i)
  if(only&&!only.includes(cat.split('_')[0]))return
  const base=name(o.material)||(o.isInstancedMesh?'WP_'+(o.name||cat)+'_'+hex(color):'WP_'+cat+'_'+hex(color))
  const mname=o.isInstancedMesh&&o.instanceColor?'WP_'+(o.name||cat).replace(/[^\w-]/g,'_')+'_'+hex(color):base
  const mat=w.material(mname,o.material,color,keepEmissive(o)?emissiveOf(o.material):null)
  w.place(need(cat),o.name||mname.replace(/^WP_/,''),o.geometry,matrix,mat)
 },skip)
 return w
}

function exportWalkers(app,file){
 const w=new Writer('Winter Post UE5 exporter / three r160'),top=w.group('Walkers')
 const crowd=app.run('crowd'),walkers=app.run('walkers'),crowdMat=app.run('crowdMat')
 walkers.forEach(({m},j)=>{m.updateMatrixWorld(true)})
 const people=new Map()
 for(const {mesh,parts} of crowd)for(const {o,m,color} of parts){
  if(!people.has(m))people.set(m,w.group('Walker_'+String(people.size).padStart(2,'0'),top))
  w.place(people.get(m),o.name||'part',mesh.geometry,o.matrixWorld.clone(),w.material('WP_Walker_'+hex(color),crowdMat,color))
 }
 return w
}

// Spruce.glb is already glTF. Re-tint it exactly as the street does and lift it onto the planter.
function exportTree(file){
 const b=fs.readFileSync(path.join(folder,'Spruce.glb'))
 const jl=b.readUInt32LE(12),doc=JSON.parse(b.subarray(20,20+jl)),bin=b.subarray(20+jl)
 const lin=h=>new T.Color(h).toArray()
 for(const m of doc.materials){
  const textured=!!m.pbrMetallicRoughness.baseColorTexture
  m.name=textured?'WP_Spruce_Sprays':'WP_Spruce_Scaffold'
  m.pbrMetallicRoughness.baseColorFactor=[...lin(textured?0x568272:0x70472c),1]
  if(textured)m.emissiveFactor=lin(0x06110e)
 }
 const rootNode=doc.scenes[doc.scene||0].nodes[0]
 const holder=doc.nodes.push({name:'StreetTree',translation:[0,.485,0],children:[rootNode]})-1
 doc.scenes[doc.scene||0].nodes=[holder]
 doc.asset.generator='Winter Post UE5 exporter (re-tinted Spruce.glb)'
 const json=Buffer.from(JSON.stringify(doc)),pj=Buffer.concat([json,Buffer.alloc((-json.length)&3,32)])
 const u32=(...a)=>Buffer.from(new Uint32Array(a).buffer)
 return Buffer.concat([u32(0x46546c67,2,12+pj.length+8+bin.length),u32(pj.length,0x4e4f534a),pj,bin])
}

// Snapshot the three web lighting presets (day, dusk, night) so UE can reproduce them.
function presets(app){
 const name=namer(app),result={}
 app.run('mode=3;lit=true')
 const rigs=app.run('rigs')
 for(const [i,id] of ['day','dusk','night'].entries()){
  app.run(`season.selectedIndex=${i};applySky()`)
  const [bg,c,strength,ambient,power,x,y,z]=rigs[i]
  const lin=h=>new T.Color(h).toArray().map(v=>+v.toFixed(5))
  const emissive={}
  for(const [,m] of app.run('mats')){
   const n=name(m)
   if(!n||!m.emissive)continue
   const e=m.emissive.clone().multiplyScalar(m.emissiveIntensity??1)
   if(e.r+e.g+e.b>0)emissive[n]=e.toArray().map(v=>+v.toFixed(5))
  }
  const halo=app.run('halo'),hemi=app.run('skyLight'),haze=app.run('haze')
  result[id]={
   note:'Colours are linear RGB. Directions point from the scene origin towards the light, in glTF axes (Y up, metres).',
   background:lin(bg),fog:{color:lin(haze.color.getHex()),near:haze.near,far:haze.far},
   sky:{zenith:['#8bb3d1','#bd8892','#0d1733'][i],horizon:['#f2edda','#ffdca3','#40516b'][i]},
   sun:{color:lin(c),intensity:strength,direction:new T.Vector3(x,y,z).normalize().toArray().map(v=>+v.toFixed(4))},
   hemisphere:{sky:lin(ambient),ground:lin(hemi.groundColor.getHex()),intensity:power},
   treeHalo:{color:lin(halo.color.getHex()),intensity:halo.intensity,distance:halo.distance,decay:halo.decay,position:halo.position.toArray()},
   pavementSpill:app.run('finishes.spill.value'),displayFill:app.run('displayFill.value'),
   snow:i===2,emissive
  }
 }
 return result
}

function detailSource(){
 const local=path.join(root,'compare/claude/detail.cjs')
 if(fs.existsSync(local))return {code:fs.readFileSync(local,'utf8'),from:'compare/claude/detail.cjs'}
 try{return {code:execFileSync('git',['show',detailRef+':compare/claude/detail.cjs'],{cwd:root,encoding:'utf8'}),
  from:detailRef+'@'+execFileSync('git',['rev-parse','--short',detailRef],{cwd:root,encoding:'utf8'}).trim()}}
 catch{return null}
}
function loadDetail(code){
 const m={exports:{}}
 new Function('module','exports','require',code)(m,m.exports,require)
 return m.exports
}

// ---------- Run ----------
// Last commit that touched the scene sources, so the manifest is stable across unrelated commits.
const manifest={source:{commit:execFileSync('git',['log','-1','--format=%H','--','whitebox','london/addons'],{cwd:root,encoding:'utf8'}).trim(),three:T.REVISION},files:{}}
function save(file,w,extra={}){
 const bytes=w instanceof Buffer?w:w.glb()
 fs.writeFileSync(path.join(out,file),bytes)
 manifest.files[file]={bytes:bytes.length,sha256:crypto.createHash('sha256').update(bytes).digest('hex'),...(w.stats?{...w.stats,materials:w.doc.materials.length,meshes:w.doc.meshes.length}:{}),...extra}
 console.log(file,manifest.files[file])
}

const app=boot('london()')
save('WinterPost_Street.glb',exportStreet(app,'WinterPost_Street.glb'))
save('WinterPost_Walkers.glb',exportWalkers(app,'WinterPost_Walkers.glb'),{note:'Static rest pose. Walk cycle stays in the web build until the UE skeletal rig exists.'})
save('WinterPost_Tree.glb',exportTree('WinterPost_Tree.glb'),{note:'Spruce.glb re-tinted as on the street, lifted 0.485 m onto the planter.'})
fs.writeFileSync(path.join(out,'lighting-presets.json'),JSON.stringify(presets(app),null,1)+'\n')

// Oxford Circus corner (Peter Robinson) alone, before and after the PR 15 detail pass.
// finishStreet() also textures the road and paving, which the corner alone never creates.
const PREP='for(const k of [0x8a8881,0xbcbcb4,0x9e9d96])if(!mats.has(k))mats.set(k,new T.MeshStandardMaterial({color:k,roughness:1}));'
// The corner alone skips london(), so apply the street's finishing tints explicitly.
const corner=boot('oxford(1,-1)')
corner.run(PREP+'finishes=finishStreet()')
save('OxfordCorner_Base.glb',exportStreet(corner,'OxfordCorner_Base.glb'))
const det=detailSource()
if(det){
 const corner=boot('oxford(1,-1)')
 loadDetail(det.code)(T,corner.run('street'))
 // detail.cjs matches parts by untinted colour, so tint afterwards. Its parts adopt the shared
 // material of the same source colour, which keeps the PR 15 palette on the street's finish.
 const mats=corner.run('mats')
 corner.run('street').traverse(o=>{if(o.userData.claude&&mats.has(o.material.color.getHex()))o.material=mats.get(o.material.color.getHex())})
 corner.run(PREP+'finishes=finishStreet()')
 save('OxfordCorner_Detail.glb',exportStreet(corner,'OxfordCorner_Detail.glb'),{detailFrom:det.from})
 manifest.detailFrom=det.from
}else console.warn('PR 15 detail.cjs not found at '+detailRef+'. Run git fetch origin claude/oxford-detail. Skipped OxfordCorner_Detail.glb.')
fs.writeFileSync(path.join(out,'manifest.json'),JSON.stringify(manifest,null,1)+'\n')
