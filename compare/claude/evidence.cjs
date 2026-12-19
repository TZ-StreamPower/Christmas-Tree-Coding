// Claude evidence: per-part triangle ledger and before/after composites.
// Run from compare/ after: node extract.cjs && node inspect.cjs && node extract.cjs --detail && node inspect.cjs detail
// Writes claude/parts.json and claude/*.png. Reads only local repo files.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),zlib=require('node:zlib')
const T=require('three'),{PNG}=require('pngjs')
const here=__dirname,root=path.join(here,'..')
// Same scene boot as extract.cjs.
const folder=path.join(root,'../whitebox')
const harness=fs.readFileSync(path.join(folder,'release.test.cjs'),'utf8').split('const app=boot()')[0]
const source=fs.readFileSync(path.join(folder,'index.html'),'utf8')
const scene=source.replace(/\nlondon\(\)\s*\n[\s\S]*/, '\noxford(1,-1)\n')
const read=file=>file==='index.html'?scene+'</script>':fs.readFileSync(path.join(folder,file),'utf8')
const boot=vm.runInNewContext(harness.slice(harness.indexOf('function boot'))+'\nboot',{T,vm,read,console,URLSearchParams})
const street=boot().run('street')
require('./detail.cjs')(T,street)
const tris=g=>(g.index?g.index.count:g.attributes.position.count)/3
const parts={}
street.traverse(o=>{
 if(!o.isMesh)return
 const k=o.userData.claude||o.userData.claudeRetired
 if(!k)return
 const e=parts[k]||(parts[k]={meshes:0,added:0,retiredMeshes:0,retired:0})
 if(o.userData.claude){e.meshes++;e.added+=tris(o.geometry)}else{e.retiredMeshes++;e.retired+=tris(o.geometry)}
})
const meta=id=>JSON.parse(fs.readFileSync(path.join(root,id+'.json'),'utf8'))
const base=meta('corner'),detail=meta('detail')
const sum=k=>Object.values(parts).reduce((a,e)=>a+e[k],0)
const gz=id=>zlib.gzipSync(fs.readFileSync(path.join(root,id+'.bin')),{level:9}).length
const ledger={baseline:{...base,gzip:gz('corner')},detail:{...detail,gzip:gz('detail')},added:sum('added'),retired:sum('retired'),parts}
if(base.triangles+ledger.added-ledger.retired!==detail.triangles)throw Error('Ledger does not balance')
fs.writeFileSync(path.join(here,'parts.json'),JSON.stringify(ledger,null,1)+'\n')
console.log(ledger)

// Composites: full frames side by side, and 2x close-ups of the four review areas.
const img=f=>PNG.sync.read(fs.readFileSync(path.join(root,f)))
function compose(out,pairs,[x,y,w,h],s){
 const gap=8,W=w*s,Hh=h*s,o=new PNG({width:W*2+gap,height:(Hh+gap)*pairs.length-gap})
 o.data.fill(255)
 pairs.forEach(([a,b],row)=>[img(a),img(b)].forEach((p,col)=>{
  for(let yy=0;yy<Hh;yy++)for(let xx=0;xx<W;xx++){
   const si=((y+Math.floor(yy/s))*p.width+x+Math.floor(xx/s))*4,di=((row*(Hh+gap)+yy)*o.width+col*(W+gap)+xx)*4
   for(let c=0;c<4;c++)o.data[di+c]=p.data[si+c]
  }
 }))
 fs.writeFileSync(path.join(here,out),PNG.sync.write(o))
}
compose('before-after.png',[['corner-shade.png','detail-shade.png']],[150,40,420,980],1)
compose('before-after-flat.png',[['corner-flat.png','detail-flat.png']],[150,40,420,980],1)
const areas={'closeup-side-windows':[430,300,140,300],'closeup-roof':[180,55,380,230],'closeup-capitals-balcony':[170,280,320,200],'closeup-shopfront':[165,770,390,220]}
for(const [k,r] of Object.entries(areas))compose(k+'.png',[['corner-shade.png','detail-shade.png']],r,2)
