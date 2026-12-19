// Regression checks for the UE5 glTF export. CPU only.
// THREE_CJS=<path to three.cjs> node --test ue5/export/export.test.cjs
const test=require('node:test'),assert=require('node:assert/strict')
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),{execFileSync}=require('node:child_process')
const out=fs.mkdtempSync(path.join(os.tmpdir(),'wp-ue5-'))
execFileSync(process.execPath,[path.join(__dirname,'export-gltf.cjs'),'--out',out],{stdio:'pipe',env:process.env})
const manifest=JSON.parse(fs.readFileSync(path.join(out,'manifest.json'),'utf8'))
function gltf(file){
 const b=fs.readFileSync(path.join(out,file))
 assert.equal(b.readUInt32LE(0),0x46546c67);assert.equal(b.readUInt32LE(8),b.length)
 return JSON.parse(b.subarray(20,20+b.readUInt32LE(12)))
}
test('Oxford corner matches the PR 15 ledger exactly',()=>{
 assert.equal(manifest.files['OxfordCorner_Base.glb'].nodes,223)
 assert.equal(manifest.files['OxfordCorner_Base.glb'].triangles,7450)
 // Detail needs the PR 15 branch: git fetch origin claude/oxford-detail
 if(!manifest.files['OxfordCorner_Detail.glb'])return
 assert.equal(manifest.files['OxfordCorner_Detail.glb'].nodes,639)
 assert.equal(manifest.files['OxfordCorner_Detail.glb'].triangles,14690)
})
test('street keeps every generator group and the 288 tree bulbs',()=>{
 const doc=gltf('WinterPost_Street.glb'),top=doc.nodes[doc.scenes[0].nodes[0]]
 const groups=Object.fromEntries(top.children.map(i=>[doc.nodes[i].name,(doc.nodes[i].children||[]).length]))
 for(const k of ['Streetscape','Frontage','Oxford','Landmark','Addon_ShopWindows','Addon_Kerb','Addon_Kerbside'])assert.ok(groups[k]>0,k)
 assert.equal(groups.TreeLights,288)
 assert.equal(groups.Addon_ShopWindows,372)
 assert.equal(groups.Addon_Kerb,156)
})
test('colours stay in linear sRGB and match the web palette',()=>{
 const doc=gltf('WinterPost_Street.glb')
 const brass=doc.materials.find(m=>m.name==='WP_b69354')
 // finishStreet() retints brass to 0xc79c54, roughness .39, metalness .26.
 const lin=c=>(c/255)<=.04045?(c/255)/12.92:(((c/255)+.055)/1.055)**2.4
 brass.pbrMetallicRoughness.baseColorFactor.slice(0,3).forEach((v,i)=>assert.ok(Math.abs(v-lin([0xc7,0x9c,0x54][i]))<1e-4))
 assert.equal(brass.pbrMetallicRoughness.roughnessFactor,.39)
})
test('tree is re-tinted and lifted onto the planter',()=>{
 const doc=gltf('WinterPost_Tree.glb')
 assert.deepEqual(doc.nodes[doc.scenes[0].nodes[0]].translation,[0,.485,0])
 assert.ok(doc.materials.some(m=>m.name==='WP_Spruce_Sprays'))
})
test('exports are deterministic',()=>{
 for(const [file,meta] of Object.entries(manifest.files)){
  const committed=path.join(__dirname,'../assets',file)
  if(fs.existsSync(committed)&&manifest.source.commit===JSON.parse(fs.readFileSync(path.join(__dirname,'../assets/manifest.json'))).source.commit)
   assert.equal(meta.sha256,JSON.parse(fs.readFileSync(path.join(__dirname,'../assets/manifest.json'))).files[file].sha256,file)
 }
})
test('lighting presets cover day, dusk and night',()=>{
 const p=JSON.parse(fs.readFileSync(path.join(out,'lighting-presets.json'),'utf8'))
 assert.deepEqual(Object.keys(p),['day','dusk','night'])
 assert.ok(p.night.snow&&!p.day.snow)
 assert.ok(Object.keys(p.night.emissive).length>=9)
})
