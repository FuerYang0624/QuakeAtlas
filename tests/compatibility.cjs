/* Optional companion to atlas.cjs. WebKit exercises native mobile select sizing. */
"use strict";
const {webkit,chromium}=require('playwright');
const assert=require("node:assert/strict");
const base=process.env.QA_URL||'http://127.0.0.1:8000/';
(async()=>{
 const b=process.env.QA_ENGINE==='chrome'?await chromium.launch({headless:true,channel:'chrome'}):await webkit.launch({headless:true});
 try{
 const errors=[];
 for(const [width,height,english] of [[1440,910],[390,844],[320,640,true],[510,332,true],[844,390],[1024,768,true]]){
   const page=await b.newPage({viewport:{width,height},locale:'zh-CN',isMobile:width<930,hasTouch:width<930});
   page.setDefaultTimeout(base.startsWith('https')?45000:9500);
   page.on('pageerror',e=>{errors.push(e.message);console.warn('js',e.message)});
   await page.goto(base+'?locate=3310'+(english?'&lang=en':''),{waitUntil:'domcontentloaded'});
   const l=sel=>page.locator(sel).first();
   const click=async sel=>width<930?l(sel).tap():l(sel).click();
   await l('.pair-open').waitFor();
   assert(await page.locator('.focus-stat a').evaluateAll(links=>links.length>0&&links.every(a=>{
     const rect=a.getBoundingClientRect(),card=a.closest('.focus-card').getBoundingClientRect();
     return rect.height>=24&&rect.right<=card.right+1&&a.getAttribute('aria-label')?.includes('90');
   })),'Recent-paper links need room and an event-specific label');
   await click('.pair-open');await l('.pair-row').waitFor();
   await click('[data-change="1"]');await l('.pair-query input').fill('2026年委瑞内拉');
   await click('[data-pick="3309"]');await l('.pair-title a').waitFor();
   await click('.pair-title a');await l('.shared-info').waitFor();
   await page.goBack();await l('.pair-title a').waitFor();
   await click('dialog .dismiss');await page.waitForFunction(()=>!document.querySelector('dialog').open);
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'Directory wider than the screen');
   await click('[data-act=map]');await l('#world-map canvas[data-zoom]').waitFor();
   const quality=async()=>l('#atlas-detail').innerText();
   const inspect=async()=>{
    const result=await page.evaluate(()=>{
     const rects=Array.from(document.querySelectorAll('.map-label')).map(l=>l.getBoundingClientRect());
     const body=document.querySelector('dialog');
     const bounds=document.querySelector('#world-map').getBoundingClientRect();
     const overlap=rects.filter((a,i)=>rects.slice(i+1).some(b=>a.left<b.right&&b.left<a.right&&a.top<b.bottom&&b.top<a.bottom));
     const out=rects.filter(a=>a.left<bounds.left||a.right>bounds.right||a.top<bounds.top||a.bottom>bounds.bottom);
     const wide=Array.from(body.querySelectorAll('.atlas-header,.atlas-credit,.layer-toggle,.atlas-find,.atlas-scope,.atlas-list,.dialog-panel,.atlas-row')).filter(n=>n.clientWidth&&n.clientWidth<n.scrollWidth-1).map(n=>n.className);
     const controls=[...body.querySelectorAll('.atlas-header h2,.atlas-scope,.layer-toggle,.atlas-share,.dismiss')].map(n=>n.getBoundingClientRect());
     const collide=controls.some((r,i)=>controls.slice(i+1).some(s=>r.left<s.right&&s.left<r.right&&r.top<s.bottom&&s.top<r.bottom));
     if(collide||bounds.height<190)wide.push('map toolbar or height');
     return {n:rects.length,out:out.length,overlap:overlap.length,wide,overflow:body.scrollWidth-body.clientWidth,page:document.documentElement.scrollWidth-innerWidth}
    });assert(!result.overlap&&!result.out&&result.overflow<2&&result.page<2&&!result.wide.length,JSON.stringify(result));return result.n;
   };
   const initial=await inspect();
   await click('[data-map=centre]');await l('.map-label.picked[data-tag="3310"]').waitFor();
   await l('[data-map=plates]').click();await l('.plate-source').waitFor();
   const size=await l('#world-map canvas').boundingBox();
   const scale=async()=>+await l('#world-map canvas').getAttribute('data-zoom');
   for(let i=0;i<6&&(await scale())*size.width/360<20;i++){await click('[data-map=in]');await page.waitForTimeout(185)}
   await page.waitForFunction(()=>document.querySelector('#atlas-detail')?.textContent==='1′');
   await page.waitForTimeout(260);
   const n=await inspect();
   assert(n>0,'No labels visible at regional scale');
   console.log(width,height,await quality(),'labels',initial,n);
   await click('.map-label.picked');await l('.ev-lead').waitFor();
   assert(page.url().includes('/e/3310/'));
   await page.goBack();await l('.map-label.picked').waitFor();
   await inspect();

   // Test what would reach the clipboard without replacing its real contents.
   await page.evaluate(()=>Object.defineProperty(navigator,'clipboard',
     {configurable:true,value:{writeText:async text=>{window.copiedMap=text}}}));
   await l('.atlas-scope select').selectOption('70');
   await l('#atlas-q').fill('private-unshared-phrase');
   const camera=()=>l('#world-map canvas').evaluate(c=>({...c.dataset}));
   const prev=await camera();
   await click('.atlas-share');await page.waitForFunction(()=>window.copiedMap);
   const copied=new URL(await page.evaluate(()=>window.copiedMap)),params=copied.searchParams;
   assert.equal(copied.origin+copied.pathname,base);
   assert.deepEqual([...params.keys()].sort(),[...(english?['lang']:[]),'layer','locate','map','plates']);
   assert.equal(params.get('lang'),english?'en':null);
   assert.equal(params.get('layer'),'70');assert.equal(params.get('plates'),'1');
   assert.equal(params.get('locate'),'3310');assert(!copied.href.includes('private'));
   await page.goto(copied.href,{waitUntil:'domcontentloaded'});
   await l('.map-label.picked[data-tag="3310"]').waitFor();
   await l('.plate-source').waitFor();
   assert.equal(await l('#atlas-q').inputValue(),'');
   assert.equal(await l('.atlas-scope select').inputValue(),'70');
   const next=await camera();
   for(const key of ['zoom','lon','lat'])assert(Math.abs(+prev[key]-next[key])<.002,key+' changed on open');
   await inspect();await click('.map-label.picked');await l('.ev-lead').waitFor();
   assert(page.url().includes('/e/3310/'));
   await page.goBack();await l('.map-label.picked[data-tag="3310"]').waitFor();
   await click('dialog .dismiss');
   await page.waitForFunction(()=>!document.querySelector('dialog').open&&!new URLSearchParams(location.search).has('map'));
   const after=new URL(page.url()).searchParams;
   assert.equal(after.get('locate'),'3310');
   for(const name of ['labels','plates','layer'])assert(!after.has(name));
   console.log('copied map',width,params.get('map'));
   if(width===1440){
     await page.goto(base+'?map=0,98,NaN',{waitUntil:'domcontentloaded'});
     await l('.pair-open').waitFor();await page.waitForFunction(()=>!new URLSearchParams(location.search).has('map'));
     assert.equal(await page.locator('dialog[open]').count(),0);
   }
   await page.close();
 }
 assert.deepEqual(errors,[]);
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
