// Offline inspection renders only. Timings from this script are not GPU timings.
const fs=require('node:fs'),T=require('three'),{PNG}=require('pngjs')
const name=process.argv[2]||'corner'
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
const base=new Float32Array(w*h*3),shade=new Float32Array(w*h*3)
function draw(first){
 const z=first?shadow:depth
 for(let i=0;i<f.length;i+=27){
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
   for(let j=-2;j<=2;j++)for(let k=-2;k<=2;k++)if(shadow[(sy+j)*w+sx+k]<sz+.024)exposed+=.04
   for(let ch=0;ch<3;ch++){
    const color=f[i+6+ch]
    base[id*3+ch]=color*(.48+.52*light)
    shade[id*3+ch]=color*((.34+.18*n.y)*(.78+ch*.18)+light*exposed*(1.03-.19*ch))
   }
  }
 }
}
draw(true);draw(false)
for(const [key,data] of [['flat',base],['shade',shade]]){
 const img=new PNG({width:w/2,height:h/2})
 for(let y=0;y<h;y+=2)for(let x=0;x<w;x+=2){
  const idx=y*w+x,offset=y*w+x*2
  const vals=[0,0,0]
  for(const p of [idx,idx+1,idx+w,idx+w+1]){
   let ao=1
   if(data===shade&&depth[p]>-90){
    for(const d of [4,12,28,50])for(const q of [p-d,p+d,p-w*d,p+w*d]){
     const diff=depth[q]-depth[p]
     if(diff>d*.011&&diff<1.1)ao-=.043
    }
   }
   for(let c=0;c<3;c++)vals[c]+=depth[p]<-90?[242,237,224][c]:Math.min(255,255*Math.pow(data[3*p+c]*ao,1/2.2))
  }
  for(let c=0;c<3;c++)img.data[offset+c]=vals[c]/4
  img.data[offset+3]=255
 }
 fs.writeFileSync(name+'-'+key+'.png',PNG.sync.write(img))
}
