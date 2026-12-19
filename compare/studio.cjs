// Regenerate both sides in one process so a stale PNG cannot enter review.
const fs=require('node:fs'),crypto=require('node:crypto')
process.chdir(__dirname)
const detail=process.argv.includes('--detail')
if(detail&&!fs.existsSync('claude/detail.cjs'))throw Error('Missing reviewed compare/claude/detail.cjs')
function run(file,...args){
 process.argv=[process.execPath,file,...args]
 delete require.cache[require.resolve('./'+file)]
 require('./'+file)
}
const modes=['flat','shade','day','dusk','night']
function render(id){
 run('extract.cjs',...(id==='detail'?['--detail']:[]))
 const info=JSON.parse(fs.readFileSync(id+'.json'))
 if(info.sha256!==crypto.createHash('sha256').update(fs.readFileSync(id+'.bin')).digest('hex'))throw Error('Mesh mismatch')
 run('inspect.cjs',id)
 run('finish.cjs',id)
 const imgs=modes.map(key=>{
  const b=fs.readFileSync(id+'-'+key+'.png')
  if(b.readUInt32BE(16)!==720||b.readUInt32BE(20)!==1080)throw Error('Resolution mismatch')
  return 'data:image/png;base64,'+b.toString('base64')
 })
 return {imgs,tri:info.triangles,hash:info.sha256}
}
const a=render('corner'),b=detail?render('detail'):a
if(detail&&a.hash===b.hash)throw Error('No geometry or colour change')
const page=`<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Oxford Circus · Winter Post</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f6f1e5;color:#153e39;text-align:center;font:14px system-ui}main{max-width:560px;margin:auto;padding:14px 10px}header{font:11px Georgia;letter-spacing:4px;color:#865c29}h1{font:normal 32px Georgia;margin:7px}figure{position:relative;width:min(100%,43vh);margin:12px auto;aspect-ratio:2/3;outline:1px solid #ab905a;outline-offset:3px}img{width:100%;height:100%;position:absolute;inset:0}i{position:absolute;height:100%;border-left:2px solid #d6b269;pointer-events:none}input{position:absolute;inset:0;width:100%;height:100%;margin:0;opacity:0;cursor:ew-resize;touch-action:pan-y}figure:focus-within{outline:3px solid #92601f}i:after{content:'↔';position:absolute;top:57%;left:-16px;color:#fff;background:#15453f;border:1px solid #d6b269;border-radius:50%;width:30px;line-height:30px}button{padding:10px 9px;background:none;color:inherit;border:1px solid #b6af94;border-radius:20px;font:inherit}button[aria-pressed=true]{background:#17483f;color:white}nav{display:flex;gap:4px;justify-content:center}p{margin:10px 0}small{color:#53635e}
</style><main><header>WINTER POST &nbsp; ✧ &nbsp; LONDON</header><h1>Oxford Circus</h1>
<small>Peter Robinson · 街角立面研究</small>
<figure><img id="right" alt="当前方案"><img id="left" alt="原始立面"><i></i><input type="range" aria-label="原始立面显示比例" value="36"></figure>
<p aria-live="polite"></p><nav></nav><p>左右拖动分界线 · 点选光照</p>
<small>CPU 静帧 · 720 × 1080 · ${a.tri.toLocaleString('en-US')}${detail?' → '+b.tri.toLocaleString('en-US'):''} 三角面</small></main>
<script>
const A=${JSON.stringify(a.imgs)},B=${detail?JSON.stringify(b.imgs):'A'},dual=B!==A
const q=s=>document.querySelector(s),range=q('input'),names=['基础光','阴影','白天','晚霞','雪夜']
function split(){q('#left').style.clipPath='inset(0 '+(100-range.value)+'% 0 0)';q('i').style.left=range.value+'%'}
range.oninput=split
function show(j){
 q('#left').src=A[dual?j:0];q('#right').src=B[j]
 q('p').textContent=dual?'原版 ↔ 精雕 · '+names[j]:'基础光 ↔ '+names[j]+' · 同一模型'
 Array.from(q('nav').children).forEach((el,k)=>el.setAttribute('aria-pressed',k===j))
}
names.forEach((name,j)=>{let el=document.createElement('button');el.textContent=name;el.onclick=()=>show(j);q('nav').append(el)})
split();show(4)
</script></html>`
new (require('node:vm').Script)(page.split('<script>')[1].split('</script>')[0])
fs.writeFileSync('Oxford-Studio.html',page)
