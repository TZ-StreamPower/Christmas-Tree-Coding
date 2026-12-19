// Offline inspection renders only. Timings from this script are not GPU timings.
const fs=require('node:fs'),T=require('three'),{PNG}=require('pngjs')
const name=process.argv[2]||'corner'
if(!['corner','detail'].includes(name))throw Error('Expected corner or detail')
const buf=fs.readFileSync(name+'.bin')
const f=new Float32Array(buf.buffer,buf.byteOffset,buf.byteLength/4)
const V=(...args)=>new T.Vector3(...args)
const center=V(10.75,8,-5.75),sun=V(-.88,.78,.27).normalize(),eye=V(-1,.37,1).normalize()
const w=1440,h=2160
function project(dir){
 const u=V().crossVectors(V(0,1,0),dir).normalize(),v=V().crossVectors(dir,u).normalize()
 return p=>[w/2+p.dot(u)*108,h/2-p.dot(v)*108,p.dot(dir)]
}
const pEye=project(eye),pSun=project(sun)
const shadow=new Float32Array(w*h).fill(-100),depth=new Float32Array(w*h).fill(-100)
const material=new Uint32Array(w*h),normals=new Float32Array(w*h*3),sunlight=new Float32Array(w*h)
const palette=new Map()
const code=i=>{
 const c=new T.Color(f[i+6],f[i+7],f[i+8]),hex=c.getHex()
 if(!palette.has(hex))palette.set(hex,[c.r,c.g,c.b])
 return hex
}
function draw(first){
 const z=first?shadow:depth
 for(let i=0;i<f.length;i+=27){
  const hex=code(i)
  const pos=[0,9,18].map(j=>V().fromArray(f,i+j).sub(center))
  const [A,B,C]=pos.map(pSun),[a,b,c]=first?[A,B,C]:pos.map(pEye)
  const [nx,ny,nz]=[0,9,18].map(j=>V().fromArray(f,i+j+3))
  const bx=b[0]-a[0],by=b[1]-a[1],cx=c[0]-a[0],cy=c[1]-a[1]
  const det=bx*cy-by*cx
  if(Math.abs(det)<1e-6)continue
  const left=Math.max(0,Math.ceil(Math.min(a[0],b[0],c[0]))),right=Math.min(w-1,Math.floor(Math.max(a[0],b[0],c[0])))
  const top=Math.max(0,Math.ceil(Math.min(a[1],b[1],c[1]))),bottom=Math.min(h-1,Math.floor(Math.max(a[1],b[1],c[1])))
  const n=V()
  for(let y=top;y<=bottom;y++)for(let x=left;x<=right;x++){
   const t=((x-a[0])*cy-(y-a[1])*cx)/det,v=((y-a[1])*bx-(x-a[0])*by)/det,r=1-v-t
   if(Math.min(t,v,r)<-1e-7)continue
   const zz=a[2]*r+b[2]*t+c[2]*v,id=x+y*w
   if(zz<=z[id])continue
   z[id]=zz
   if(first)continue
   n.copy(nx).multiplyScalar(r).addScaledVector(ny,t).addScaledVector(nz,v).normalize()
   if(n.dot(eye)<0)n.negate()
   const light=Math.max(0,n.dot(sun))
   const sx=Math.round(r*A[0]+t*B[0]+v*C[0]),sy=Math.round(r*A[1]+t*B[1]+v*C[1]),sz=r*A[2]+t*B[2]+v*C[2]
   let exposed=0
   for(let j=-2;j<=2;j++)for(let k=-2;k<=2;k++)if(sy+j<0||sy+j>=h||sx+k<0||sx+k>=w||shadow[(sy+j)*w+sx+k]<sz+.024)exposed+=.04
   material[id]=hex
   normals[id*3]=n.x;normals[id*3+1]=n.y;normals[id*3+2]=n.z
   sunlight[id]=light*exposed
  }
 }
}
draw(true);draw(false)

// Spatially anchored finishes. Use the same surfaces for every time of day.
const right=V().crossVectors(V(0,1,0),eye).normalize(),up=V().crossVectors(eye,right)
const pos=V(),N=V()
const frac=x=>x-Math.floor(x)
const hash=(x,y)=>frac(Math.sin(x*99.41+y*38.16)*4129.371)
const seam=(x,k)=>Math.abs(frac(x)-.5)>.5-k
const sets=[
 ['day',[234,236,223],[.34,.4,.46],[.94,.82,.62],.07],
 ['dusk',[239,200,164],[.29,.24,.32],[1.29,.65,.29],.57],
 ['night',[24,40,61],[.073,.113,.183],[.08,.135,.26],1]
]
const images=sets.map(()=>new Float32Array(w*h*3))
for(let y=0;y<h;y++)for(let x=0;x<w;x++){
 const id=y*w+x,z=depth[id]
 if(z<-90)continue
 N.fromArray(normals,id*3)
 pos.copy(center).addScaledVector(eye,z).addScaledVector(right,(x-w/2)/108).addScaledVector(up,(h/2-y)/108)
 const X=pos.x,Y=pos.y,Z=pos.z,hex=material[id],albedo=palette.get(hex)
 const glass=hex===0x3a5054,roof=hex===0x49736b,metal=hex===0xb69354
 const stone=hex===0xebe0c4,grain=hash(x,y)-.5
 const turn=Math.atan2(Z+7.5,11.5-X),wall=X>11.5?X-11.5:turn*3.56
 let ao=1
 for(const d of [4,12,28,50])for(const q of [id-d,id+d,id-w*d,id+w*d]){
  const diff=depth[q]-z
  if(diff>d*.011&&diff<1.1)ao-=.044
 }
 const key=sunlight[id]
 let relief=1+.053*grain
 if(stone&&Math.abs(N.y)<.3){
  const row=Math.floor(Y/.435),col=Math.floor(wall/1.12+.5*(row%2))
  relief*=.96+.075*hash(row,col)
  if(seam(Y/.435,.014)||seam(wall/1.12+.5*(row%2),.006))relief*=.8
 }
 if(roof){
  const copper=X>11.5?X*2.2:turn*6.35
  relief*=.79+.27*hash(Math.floor(copper),1)+.06*Math.cos(Y*18+turn)
  if(seam(copper,.029))relief*=.47
  if(seam(copper+.047,.014))relief*=1.6
 }
 const level=Math.floor((Y-4.17)/2.92),bay=Math.floor(wall/1.865)
 const glow=glass?(.15+.85*hash(bay+1,level+3))*(.61+.39*Math.sin(Y*.97+1)**2):0
 const curtain=glass?(.84+.16*Math.cos(wall*28)):1
 const shine=metal?Math.pow(Math.max(0,N.x*(-.89)+N.y*.38+N.z*.24),10):0
 for(let j=0;j<3;j++){
  const [,bg,sky,direct,night]=sets[j]
  for(let c=0;c<3;c++){
   const warm=[1,.476,.154][c]
   let light=albedo[c]*(sky[c]*(1+.52*N.y)+direct[c]*key)*ao*relief
   if(glass){
    light+=night*warm*glow*curtain*1.32+(1-.76*night)*[.06,.126,.155][c]*(.35+.65*Y/17)
   }
   if(metal)light+=warm*(shine*.49+night*.122)
   if(Y<4)light+=albedo[c]*night*warm*.35*Math.max(0,1-Math.abs(Y-2)/2)
   images[j][id*3+c]=light
  }
 }
}
for(let j=0;j<sets.length;j++){
 const [label,bg]=sets[j],img=new PNG({width:w/2,height:h/2})
 for(let y=0;y<h;y+=2)for(let x=0;x<w;x+=2){
  const idx=y*w+x,offset=y*w+x*2
  for(let c=0;c<3;c++){
   let value=0
   for(const p of [idx,idx+1,idx+w,idx+w+1])
    value+=depth[p]<-90?bg[c]:Math.min(255,255*Math.pow(Math.max(0,images[j][p*3+c]),1/2.2))
   img.data[offset+c]=value/4
  }
  img.data[offset+3]=255
 }
 fs.writeFileSync(name+'-'+label+'.png',PNG.sync.write(img))
}
