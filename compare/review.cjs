const fs=require('node:fs'),assert=require('node:assert/strict'),vm=require('node:vm')
const meta=JSON.parse(fs.readFileSync('corner.json','utf8'))
assert.equal(meta.sha256,'d09fdac4443220e25e2533e18ae192d265fb936a7471b7c4dac094ad465051a6')
assert.equal(require('node:crypto').createHash('sha256').update(fs.readFileSync('corner.bin')).digest('hex'),meta.sha256)
const image=k=>'data:image/png;base64,'+fs.readFileSync('corner-'+k+'.png').toString('base64')
const html=`<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Winter Post · 牛津街角光影对照</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f9f6ef;color:#183e37;font:15px/1.65 system-ui,sans-serif}
main{max-width:1060px;margin:auto;display:grid;grid-template-columns:1fr 1.12fr;gap:5vw;align-items:center;padding:4vh 5vw}small{letter-spacing:.18em;color:#915d32;font:12px monospace}h1{font:italic clamp(39px,5vw,70px)/1 Georgia;margin:18px 0 9px}h2{font-size:19px;margin:0 0 22px}p{max-width:30em}figure{margin:0;position:relative;isolation:isolate;overflow:hidden;aspect-ratio:2/3;background:#f2ede0;cursor:ew-resize;touch-action:pan-y}
img{position:absolute;inset:0;width:100%;pointer-events:none;user-select:none}#after{clip-path:inset(0 0 0 var(--pos))}
i{position:absolute;left:var(--pos);top:0;height:100%;width:1px;background:#8d5b29}i:after{content:'↔';position:absolute;top:50%;left:-17px;width:35px;height:35px;text-align:center;line-height:35px;background:#183e37;color:#fff;border-radius:50%}
input{width:100%;accent-color:#215448}nav{display:flex;justify-content:space-between;gap:6px}button{background:transparent;color:inherit;border:1px solid #b1aa90;padding:8px;font:inherit;flex:1;cursor:pointer}
footer{border-top:1px solid #c3b89c;margin-top:24px;padding-top:10px;font-size:12px;color:#666357}
@media(max-width:720px){main{display:flex;flex-direction:column;gap:10px;padding:15px}figure{width:min(100%,39vh);order:-1}h1{font-size:34px;margin:6px 0}h2{margin:0}p{margin:6px 0}footer{margin-top:8px}}
</style><main>
<section><small>WINTER POST　/　OXFORD CIRCUS</small><h1>Peter Robinson</h1>
<h2>同一个街角，换一套光影</h2>
<p>拖动分界线。看窗台底部的投影、柱头与檐口交界处，再看右侧的六扇窗。阴影能交代进深，窗框和屋面接缝仍需要建模。</p>
<input id="mix" type="range" min="0" max="100" value="50" aria-label="基础光占比">
<nav><button data-pos="100">基础光</button><button data-pos="50">左右对照</button><button data-pos="0">加强光影</button></nav>
<footer>223 个构件　/　7,450 个三角面　/　同机位<br>两图均为离线 CPU 渲染。右图加入阴影、环境遮蔽近似及冷暖光。仅比较光影，未测 GPU 性能。独立转角不含相邻街区及招牌文字。</footer></section>
<figure style="--pos:50%"><img alt="基础光" src="${image('flat')}"><img id="after" alt="加强光影" src="${image('shade')}"><i></i></figure></main>
<script>
const fig=document.querySelector('figure'),mix=document.querySelector('#mix')
function move(value){mix.value=value;fig.style.setProperty('--pos',mix.value+'%')}
mix.oninput=()=>move(mix.value)
function drag(e){const r=fig.getBoundingClientRect();move(100*(e.clientX-r.left)/r.width)}
fig.onpointerdown=e=>{fig.setPointerCapture(e.pointerId);drag(e)}
fig.onpointermove=e=>{if(fig.hasPointerCapture(e.pointerId))drag(e)}
for(const b of document.querySelectorAll('button'))b.onclick=()=>move(b.dataset.pos)
</script></html>`
for(const source of [html,fs.readFileSync('web.html','utf8')])new vm.Script(source.split('<script>')[1].split('</script>')[0])
fs.writeFileSync('Oxford-Compare.html',html)
