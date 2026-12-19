// RC1 A4 visual capture for whitebox/WinterPostRC1.html (built by whitebox/build.cjs).
// node london/tests/claude/rc1_capture.cjs <WinterPostRC1.html> <outDir> [views=8,10,3] [skies=0,1,2]
// Uses playwright-core with a compatible Chromium, offline, 860x660 desktop and 390x844 portrait,
// DPR 1, animation paused after the tree loads so before/after frames match.
const {chromium}=require('playwright-core')
const {pathToFileURL}=require('node:url')
const fs=require('node:fs'),path=require('node:path')
const [file,out,viewArg='8,10,3',skyArg='0,1,2']=process.argv.slice(2)
const views=viewArg.split(',').map(Number),skies=skyArg.split(',').map(Number)
const SKY=['day','dusk','night']
;(async()=>{
 fs.mkdirSync(out,{recursive:true})
 const browser=await chromium.launch({args:['--host-resolver-rules=MAP * ~NOTFOUND','--enable-unsafe-swiftshader']})
 const errors=[]
 try{
  for(const [w,h,tag] of [[860,660,'860'],[390,844,'390']]){
   const page=await browser.newPage({offline:true,viewport:{width:w,height:h},deviceScaleFactor:1})
   page.on('pageerror',e=>errors.push(e.message))
   await page.goto(pathToFileURL(path.resolve(file)).href+'#sky=day&lit=0&view=3')
   await page.waitForTimeout(6000)
   if(/失败/.test(await page.textContent('#note')))throw Error('tree failed to load')
   await page.click('#pause')
   for(const v of views)for(const s of skies){
    if(tag==='390'&&s!==2)continue
    await page.selectOption('#shot',{index:v})
    await page.selectOption('#season',{index:s})
    await page.waitForTimeout(900)
    await page.screenshot({path:path.join(out,`v${v}-${SKY[s]}-${tag}.png`)})
   }
   await page.close()
  }
 }finally{await browser.close()}
 if(errors.length){console.error(errors);process.exit(1)}
 console.log('captured',views.length,'views')
})()
