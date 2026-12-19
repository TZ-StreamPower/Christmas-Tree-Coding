// Run with three@0.160.0 and esbuild installed in the project.
const fs=require('node:fs')
const path=require('node:path')
const read=name=>fs.readFileSync(path.join(__dirname,name),'utf8')
const html=read('index.html')
// Offline QA may append probes to a separate local build.
function build(probe=''){
const js=html.split('<script type="module">')[1].split('</script>')[0]
const body=require('esbuild').buildSync({
 nodePaths:[path.resolve(path.dirname(require.resolve("three")),"../..")],
 stdin:{contents:js+'\n'+probe,resolveDir:__dirname},bundle:true,minify:true,write:false
}).outputFiles[0].text
const tree=fs.readFileSync(path.join(__dirname,'Spruce.glb')).toString('base64')
if(!body.includes('./Spruce.glb'))throw Error('Missing tree asset reference')
const license=fs.readFileSync(path.join(path.dirname(require.resolve('three')),'../LICENSE'),'utf8')
const addons=['windows','street','kerbside'].map(k=>'<script>'+read('../london/addons/'+k+'.js')+'</script>').join('')
return html.split('<script src=')[0]+addons+
 '<script>/*'+license+read('TreeGen-LICENSE.txt')+'*/\n'+
 body.replace('./Spruce.glb',()=> 'data:model/gltf-binary;base64,'+tree)+'</script></html>'
}
module.exports=build
if(require.main===module)fs.writeFileSync('WinterPostRC2.html',build())
