/* Run after tools/build.py. A real chunked response exposes naturalWidth
 * before WebP pixels are ready, which a delayed route.fulfill cannot model. */
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const http=require('node:http');
const path=require('node:path');
const {once}=require('node:events');
const engine=process.env.QA_ENGINE==='webkit'?'webkit':'chromium';
const root=path.resolve(__dirname,'../public');
const mime={html:'text/html; charset=utf-8',js:'text/javascript',css:'text/css',
  webp:'image/webp',json:'application/json',svg:'image/svg+xml',woff2:'font/woff2'};

async function run(){
 const browser=await require('playwright')[engine].launch(engine==='webkit'?{}:{channel:process.env.QA_CHANNEL||'chrome'});
 const blocked=new Map(),errors=[];
 let slow='relief.webp';
 const server=http.createServer((req,res)=>{
   const file=new URL(req.url,'http://localhost/').pathname.slice(1)||'index.html';
   if(!/^[\w.-]+$/.test(file)||!fs.existsSync(path.join(root,file))||!fs.statSync(path.join(root,file)).isFile()){
     res.writeHead(404);res.end();return;
   }
   const data=fs.readFileSync(path.join(root,file));
   res.writeHead(200,{'Content-Type':mime[file.split('.').pop()]||'application/octet-stream','Content-Length':data.length});
   if(file===slow){
     const at=Math.min(32768,Math.floor(data.length/2));
     res.write(data.subarray(0,at));
     blocked.set(res,()=>res.end(data.subarray(at)));
   }else res.end(data);
 });
 try{
   server.listen(0,'127.0.0.1');
   await once(server,'listening');
   const url='http://127.0.0.1:'+server.address().port+'/';
   const page=await browser.newPage({viewport:{width:1366,height:850},reducedMotion:'reduce',locale:'zh-CN'});
   page.setDefaultTimeout(8000);
   page.on('pageerror',e=>errors.push(e.message));
   await page.route('https://**',route=>route.abort());
   await page.goto(url+'?locate=3145',{waitUntil:'domcontentloaded'});
   await page.waitForSelector('#hero-map canvas');
   const sample=()=>page.locator('#hero-map canvas').evaluate(c=>{
     const w=Math.floor(c.width*.26),h=Math.floor(c.height*.84);
     const p=c.getContext('2d').getImageData(Math.floor(c.width*.68),Math.floor(c.height*.08),w,h).data;
     let dark=0,sea=0,land=0;
     for(let i=0;i<p.length;i+=4){
       if(p[i]<45&&p[i+1]<45&&p[i+2]<45)dark++;
       if(p[i]+4<p[i+2])sea++;
       if(p[i]>210&&p[i]-p[i+2]>6)land++;
     }
     return [dark,sea,land].map(n=>Math.round(n*100/(w*h)));
   });
   assert(blocked.size>0);
   const early=await sample();
   const pin=await page.locator('.hero-pin span').elementHandle();
   console.log(engine,'partial WebP, dark/sea/land %',early);
   await page.locator('[data-act=map]').first().click();
   await page.locator('#world-map canvas').waitFor();
   const initial=await page.locator('#atlas-detail').textContent();
   for(const release of blocked.values())release();
   await page.waitForLoadState('load');
   const final=await sample();
   console.log(engine,'finished WebP, dark/sea/land %',final);
   assert(final[0]<1 && final[1]>5 && final[2]>5,'real terrain must replace the partial image');
   assert(early[0]<1 && early[1]>5 && early[2]>5,'a real preview should be visible on slow links');
   assert.notDeepEqual(early,final,'must refine the preview');
   assert(await pin.evaluate(el=>el.isConnected),'a sharper texture must not remount the location label');
   assert(!initial.includes('6′'),'do not claim full resolution while streaming');
   await page.waitForFunction(()=>document.querySelector('#atlas-detail').textContent==='6′');
   await page.keyboard.press('Escape');
   assert.equal(await page.locator('.hero-pin').getAttribute('href').then(s=>new URL(s,url).pathname),'/e/3145/');
   assert.equal(await page.evaluate(()=>performance.getEntriesByType('navigation').length),1);
   // A cached high-resolution map can arrive before its preview. A later
   // preview must not replace the terrain or its resolution indicator.
   await page.close();
   blocked.clear();
   slow='relief-preview.webp';
   const next=await browser.newPage({viewport:{width:1366,height:850},reducedMotion:'reduce',locale:'zh-CN'});
   next.setDefaultTimeout(8000);
   next.on('pageerror',e=>errors.push(e.message));
   await next.route('https://**',route=>route.abort());
   await next.goto(url+'?locate=3145',{waitUntil:'domcontentloaded'});
   await next.locator('[data-act=map]').first().click();
   await next.waitForFunction(()=>document.querySelector('#atlas-detail')?.textContent==='6′');
   assert(blocked.size>0);
   const before=await next.locator('#hero-map canvas').elementHandle();
   for(const release of blocked.values())release();
   await next.waitForLoadState('load');
   assert.equal(await next.locator('#atlas-detail').textContent(),'6′');
   assert(await before.evaluate(c=>c.isConnected),'late preview must not replace the detailed globe');
   console.log(engine,'late preview ignored');
   assert.deepEqual(errors,[]);
 }finally{
   await browser.close();
   server.closeAllConnections();
   server.close();
 }
}
run().catch(e=>{console.error(e);process.exitCode=1});
