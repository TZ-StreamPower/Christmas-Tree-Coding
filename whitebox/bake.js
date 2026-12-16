import * as T from 'three'
import {GLTFExporter} from 'three/examples/jsm/exporters/GLTFExporter.js'
import {grow} from './package/src/grow.js'
import {rules} from './package/src/rules.js'
import {spruceShoot} from './package/src/spruce.js'
import {foliageProfile} from './package/src/foliage.js'
const p=rules({species:'Norway Spruce',height:8,seed:2203,start:.26,spread:.20,droop:.18,radius:.25,curveRes:.4,ringRes:.4,branches:52,forks:7,leafSize:.25})
const {wood,foliage}=grow(p)
const canvas=document.createElement('canvas')
canvas.width=canvas.height=768
const ctx=canvas.getContext('2d')
for(let i=0;i<4;i++){
 const shoot=spruceShoot(p,foliageProfile(p),i)
 const {span,length}=shoot
 ctx.save()
 ctx.translate(192+384*(i%2),768-384*Math.floor(i/2)-4)
 ctx.lineCap='round'
 function segment(a,b,width,value){
  ctx.strokeStyle='rgb('+[value,value,value].join(',')+')'
  ctx.lineWidth=width
  ctx.beginPath()
  ctx.moveTo(184*a.x/span,-371*a.y/length)
  ctx.lineTo(184*b.x/span,-371*b.y/length)
  ctx.stroke()
 }
 for(const {a,b,radius} of shoot.stems)segment(a,b,Math.max(4,1800*radius),148)
 for(const {a,b,light} of shoot.needles)segment(a,b,3.2,Math.round(165+65*light))
 ctx.restore()
}
const tex=new T.CanvasTexture(canvas)
tex.colorSpace=T.SRGBColorSpace
const root=new T.Group()
root.name='Picea_abies_2203'
for(const g of [wood,foliage]){
 for(const k of Object.keys(g.attributes))if(!['position','normal','uv'].includes(k))g.deleteAttribute(k)
 g.userData={}
 if(g===wood)g.deleteAttribute('uv')
 const mat=new T.MeshStandardMaterial(g===wood?{color:0x837e75}:{map:tex,alphaTest:.38,side:T.DoubleSide})
 const m=new T.Mesh(g,mat)
 m.name=g===wood?'Scaffold':'Sprays'
 root.add(m)
 console.log(m.name,g.index.count/3)
}
foliage.computeBoundingBox();console.log(JSON.stringify(foliage.boundingBox))
const bounds=new T.Box3().setFromObject(root)
console.log(JSON.stringify(bounds))
root.scale.set(4.95/(bounds.max.x-bounds.min.x),8/bounds.max.y,4.95/(bounds.max.z-bounds.min.z))
window.bake=async()=>{
 const buffer=await new GLTFExporter().parseAsync(root,{binary:true})
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([buffer]))
 a.download='Spruce.glb'
 a.click()
}
