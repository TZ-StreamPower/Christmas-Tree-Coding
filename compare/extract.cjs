// Extract the production Peter Robinson bay before global batching.
// No browser or binary asset conversion required.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm')
const crypto=require('node:crypto'),T=require('three')
if(T.REVISION!=='160')throw Error('Use three@0.160.0')
const folder=path.join(__dirname,'../whitebox')
const harness=fs.readFileSync(path.join(folder,'release.test.cjs'),'utf8').split('const app=boot()')[0]
const source=fs.readFileSync(path.join(folder,'index.html'),'utf8')
const scene=source.replace(/\nlondon\(\)\s*\n[\s\S]*/, '\noxford(1,-1)\n')
if(scene===source)throw Error('Scene entry changed')
const read=file=>file==='index.html'?scene+'</script>':fs.readFileSync(path.join(folder,file),'utf8')
const boot=vm.runInNewContext(harness.slice(harness.indexOf('function boot'))+'\nboot',{T,vm,read,console,URLSearchParams})
const {run}=boot()
const street=run('street')
if(process.argv.includes('--detail')){
 const decorate=require('./claude/detail.cjs')
 decorate(T,street)
}
street.updateMatrixWorld(true)
const mesh=[],normal=new T.Vector3(),v=new T.Vector3(),nmat=new T.Matrix3()
let objects=0
street.traverseVisible(o=>{
 if(!o.isMesh)return
 objects++
 const {position,normal:n}=o.geometry.attributes,idx=o.geometry.index
 const c=o.material.map?new T.Color(0x27594f):o.material.color
 nmat.getNormalMatrix(o.matrixWorld)
 for(let k=0;k<(idx?idx.count:position.count);k++){
  const i=idx?idx.getX(k):k
  v.fromBufferAttribute(position,i).applyMatrix4(o.matrixWorld)
  normal.fromBufferAttribute(n,i).applyMatrix3(nmat).normalize()
  mesh.push(v.x,v.y,v.z,normal.x,normal.y,normal.z,c.r,c.g,c.b)
 }
})
if(mesh.length<2700||mesh.length%27||!mesh.every(Number.isFinite))throw Error('Bad mesh')
const bytes=Buffer.from(new Float32Array(mesh).buffer)
const id=process.argv.includes('--detail')?'detail':'corner'
fs.writeFileSync(id+'.bin',bytes)
const report={id,objects,triangles:mesh.length/27,bytes:bytes.length,sha256:crypto.createHash('sha256').update(bytes).digest('hex')}
console.log(report)
fs.writeFileSync(id+'.json',JSON.stringify(report,null,2)+'\n')
