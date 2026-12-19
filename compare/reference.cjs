// Offline inspection renders only. Timings from this script are not GPU timings.
const fs=require('node:fs'),T=require('three')
const name=process.argv[2]||'corner'
const buf=fs.readFileSync(name+'.bin')
const f=new Float32Array(buf.buffer,buf.byteOffset,buf.byteLength/4)
const V=(...args)=>new T.Vector3(...args)
const center=V(10.75,8,-5.75),sun=V(-.88,.78,.27).normalize(),eye=V(-1,.37,1).normalize()
const w=720,h=1080
function project(dir){
 const u=V().crossVectors(V(0,1,0),dir).normalize(),v=V().crossVectors(dir,u).normalize()
 return p=>[w/2-.5+p.dot(u)*54,h/2-.5-p.dot(v)*54,p.dot(dir)]
}
const pEye=project(eye)
const depth=new Float64Array(w*h).fill(-20)
const base=new Float64Array(w*h*3)
function draw(){
 const z=depth
 for(let i=0;i<f.length;i+=27){
  const pos=[0,9,18].map(j=>V().fromArray(f,i+j).sub(center))
  const [a,b,c]=pos.map(pEye)
  const [nx,ny,nz]=[0,9,18].map(j=>V().fromArray(f,i+j+3))
  const bx=b[0]-a[0],by=b[1]-a[1],cx=c[0]-a[0],cy=c[1]-a[1]
  const det=bx*cy-by*cx
  if(Math.abs(det)<1e-6)continue
  const left=Math.max(0,Math.ceil(Math.min(a[0],b[0],c[0]))),right=Math.min(w-1,Math.floor(Math.max(a[0],b[0],c[0])))
  const top=Math.max(0,Math.ceil(Math.min(a[1],b[1],c[1]))),bottom=Math.min(h-1,Math.floor(Math.max(a[1],b[1],c[1])))
  const n=V()
  for(let y=top;y<=bottom;y++)for(let x=left;x<=right;x++){
   const t=((x-a[0])*cy-(y-a[1])*cx)/det,v=((y-a[1])*bx-(x-a[0])*by)/det,r=1-v-t
   if(Math.min(t,v,r)<-1e-8)continue
   const zz=a[2]*r+b[2]*t+c[2]*v,id=x+y*w
   if(zz<=z[id])continue
   z[id]=zz
   
   n.copy(nx).multiplyScalar(r).addScaledVector(ny,t).addScaledVector(nz,v).normalize()
   if(n.dot(eye)<0)n.negate()
   const light=Math.max(0,n.dot(sun))
   for(let ch=0;ch<3;ch++){
    const color=r*f[i+6+ch]+t*f[i+15+ch]+v*f[i+24+ch]
    base[id*3+ch]=color*(.48+.52*light)
   }
  }
 }
}
draw()
const head=Buffer.from('P6\n720 1080\n255\n')
const frame=Buffer.alloc(w*h*3)
let covered=0
for(let i=0;i<depth.length;i++){
 const hit=depth[i]>-20
 if(hit)covered++
 for(let c=0;c<3;c++)frame[i*3+c]=hit?Math.min(255,Math.round(255*base[i*3+c]**(1/2.2))):[242,237,224][c]
}
if(covered<100000||covered>w*h*.95)throw Error('Unexpected coverage '+covered)
fs.writeFileSync(name+'-ref.ppm',Buffer.concat([head,frame]))
console.log('covered pixels',covered)
for(const file of process.argv.slice(3)){
 const result=fs.readFileSync(file)
 if(!result.subarray(0,head.length).equals(head)||result.length!==head.length+frame.length)throw Error('Invalid 720x1080 P6')
 let sum=0,bad=0
 for(let i=0;i<frame.length;i+=3){
  let max=0
  for(let k=0;k<3;k++){
   const err=Math.abs(frame[i+k]-result[head.length+i+k])
   max=Math.max(max,err);sum+=err
  }
  if(max>8)bad++
 }
 const mae=sum/frame.length,fraction=bad/(w*h)
 console.log({file,mae,fraction})
 if(mae>1.5||fraction>.01)throw Error('Geometry or shader mismatch')
}
