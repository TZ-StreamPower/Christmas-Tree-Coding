// node whitebox/smoke.cjs /path/to/WinterPostRC1.html
const {chromium}=require('playwright-core')
const {pathToFileURL}=require('node:url')
const assert=require('node:assert/strict')
;(async()=>{
 const browser=await chromium.launch({args:['--disable-background-networking','--disable-component-update','--disable-crash-reporter','--disable-sync','--no-first-run','--metrics-recording-only','--host-resolver-rules=MAP * ~NOTFOUND','--enable-unsafe-swiftshader']})
 try{
  const page=await browser.newPage({offline:true,serviceWorkers:'block',viewport:{width:390,height:844},reducedMotion:'reduce'})
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  await page.route(/^https?:/,r=>{errors.push(r.request().url());return r.abort()})
  await page.goto(pathToFileURL(process.argv[2]).href+'#sky=night&lit=0&view=10')
  const index=id=>page.$eval(id,e=>e.selectedIndex)
  assert.equal(await index('#season'),2)
  assert.equal(await index('#shot'),10)
  assert.equal(await page.textContent('#lights'),'点灯')
  await page.click('#lights')
  assert.equal(await page.textContent('#lights'),'熄灯')
  for(const [shot,sky] of [[8,0],[9,1],[3,2]]){
   await page.selectOption('#shot',{index:shot})
   await page.selectOption('#season',{index:sky})
   await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r()))))
   assert.equal(await index('#shot'),shot)
   assert.equal(await index('#season'),sky)
  }
  await page.click('#slice')
  await page.click('#share')
  assert.match(await page.textContent('#note'),/HTML/)
  assert.deepEqual(errors,[])
  console.log('RC offline smoke passed')
 }finally{await browser.close()}
})()
