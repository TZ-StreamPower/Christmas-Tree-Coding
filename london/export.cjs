// Export the static scene as glTF 2.0 with linked meshes for Blender.
// Run in Node with Playwright installed, from the london directory.
const fs=require('node:fs'),{chromium}=require('playwright');
async function exportScene(page){
const data=await page.evaluate(()=>{
const materials={};
for(const group of addons){
 group.updateMatrixWorld(true);
 for(const mesh of group.children){
 const key="addon"+Object.keys(materials).length;
 const name=key+"_"+mesh.name.replaceAll("_","-");
 geo[key]=mesh.geometry.clone();
 // Lathe seams can contain isolated poles without a face normal.
 const {normal,position}=geo[key].attributes;
 geo[key].computeBoundingBox();
 const midY=geo[key].boundingBox.getCenter(new T.Vector3()).y;
 for(let i=0;i<normal.count;i++){
   if(new T.Vector3().fromBufferAttribute(normal,i).lengthSq()<1e-10)
     normal.setXYZ(i,0,position.getY(i)<midY?-1:1,0);
 }
 materials[key]=[mesh.material.roughness,mesh.material.metalness];
 groups[name]=Array.from({length:mesh.count},(_,i)=>{
 const m=new T.Matrix4(),c=mesh.material.color.clone();mesh.getMatrixAt(i,m);
 if(mesh.instanceColor){const tint=new T.Color();mesh.getColorAt(i,tint);c.multiply(tint)}
 return [m.premultiply(mesh.matrixWorld),c]
 })
 }
}
return {materials,
 shapes:Object.fromEntries(Object.entries(geo).filter(([k])=>Object.keys(groups).some(id=>id.startsWith(k+"_"))).map(([k,g])=>[k,[
 Array.from(g.attributes.position.array),Array.from(g.attributes.normal.array),g.index ? Array.from(g.index.array) : Array.from({length:g.attributes.position.count},(_,i)=>i)]])),
 batches:Object.fromEntries(Object.entries(groups).map(([k,v])=>[k,v.map(([m,c])=>[m.elements,c.toArray()])]))
}});
const doc={asset:{version:'2.0',generator:'West End / linked geometry'},scene:0,scenes:[{nodes:[]}],nodes:[],meshes:[],materials:[],buffers:[],bufferViews:[],accessors:[]};
const chunks=[],meshMap=new Map(),materialMap=new Map(),prims={};let offset=0;
function accessor(values,index=false,bounds=false){
 const raw=Buffer.from((index?new Uint16Array(values):new Float32Array(values)).buffer);
 const view=doc.bufferViews.push({buffer:0,byteOffset:offset,byteLength:raw.length,target:index?34963:34962})-1;
 chunks.push(raw,Buffer.alloc((-raw.length)&3));offset+=(raw.length+3)&~3;
 const acc={bufferView:view,componentType:index?5123:5126,count:values.length/(index?1:3),type:index?'SCALAR':'VEC3'};
 if(bounds)for(const op of ['min','max'])acc[op]=[0,1,2].map(i=>Math[op](...values.filter((_,j)=>j%3===i)));
 return doc.accessors.push(acc)-1
}
for(const [k,[p,n,idx]] of Object.entries(data.shapes))prims[k]={attributes:{POSITION:accessor(p,false,true),NORMAL:accessor(n)},indices:accessor(idx,true)};
for(const [id,items] of Object.entries(data.batches)){
 const [shape,kind]=id.split('_'),children=[];doc.scenes[0].nodes.push(doc.nodes.push({name:id,children})-1);
 for(const [matrix,color] of items){
 const key=kind+color.join(','),meshKey=shape+key;
 if(!materialMap.has(key)){
 const mat={name:kind+' '+materialMap.size,pbrMetallicRoughness:{baseColorFactor:[...color,1],roughnessFactor:kind==='metal'?.25:.84,metallicFactor:kind==='metal'?.25:0}};
 if(data.materials[shape])[mat.pbrMetallicRoughness.roughnessFactor,mat.pbrMetallicRoughness.metallicFactor]=data.materials[shape];
 if(['lit','glass'].includes(kind))mat.emissiveFactor=color;
 materialMap.set(key,doc.materials.push(mat)-1)
 }
 if(!meshMap.has(meshKey))meshMap.set(meshKey,doc.meshes.push({name:id,primitives:[{...prims[shape],material:materialMap.get(key)}]})-1);
 children.push(doc.nodes.push({mesh:meshMap.get(meshKey),matrix})-1)
 }}
doc.buffers.push({byteLength:offset});
const json=Buffer.from(JSON.stringify(doc)),padded=Buffer.concat([json,Buffer.alloc((-json.length)&3,32)]);
const words=(...a)=>Buffer.from(new Uint32Array(a).buffer);
const out=Buffer.concat([words(0x46546c67,2,28+padded.length+offset,padded.length,0x4e4f534a),padded,words(offset,0x004e4942),...chunks]);
fs.writeFileSync('London-Christmas.glb',out);console.log(doc.nodes.length,'nodes',out.length,'bytes')
}
(async()=>{const browser=await chromium.launch({args:['--enable-unsafe-swiftshader']});try{
const page=await browser.newPage({viewport:{width:320,height:240}});await page.addInitScript(()=>{window.requestAnimationFrame=()=>0});await page.goto(require('node:url').pathToFileURL(require('node:path').resolve('index.html')).href);
await exportScene(page)
}finally{await browser.close()}})()
