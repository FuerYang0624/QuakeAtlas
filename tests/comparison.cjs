/* On-demand comparison index, drilling into papers and preserving document state.
 * QA_URL=http://127.0.0.1:8000/ node tests/comparison.cjs */
'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const base=process.env.QA_URL||'http://127.0.0.1:8000/';
const local=['localhost','127.0.0.1'].includes(new URL(base).hostname);
async function verify(){
 const browser=await chromium.launch({channel:process.env.QA_CHANNEL||'chrome',headless:true});
 try{
   const page=await browser.newPage({locale:'zh-CN',viewport:{width:1440,height:850},reducedMotion:'reduce'});
   page.setDefaultTimeout(local?8000:70000);
   const errors=[],assets=[];
   page.on('pageerror',err=>errors.push(err.message));
   page.on('request',r=>{if(r.resourceType()==='document'||r.url().includes('.json'))assets.push(r.url())});
   const stats=()=>assets.filter(s=>s.includes('/comparison.json')).length;
   const pair=()=>new URL(page.url()).searchParams.get('pair');
   const go=path=>page.goto(new URL(path,base).href,{waitUntil:'domcontentloaded'});
   const item=sel=>page.locator(sel).first();
   const click=sel=>item(sel).click();
   const wait=sel=>item(sel).waitFor();
   const visible=()=>wait('.pair-row');
   const check=async()=>{
     const overflow=await page.locator('.pair-modal').evaluate(d=>{
       const nodes=[d,...d.querySelectorAll('.dialog-panel,.pair-side,.pair-metrics,.pair-row,.pair-choices,.pair-pick,.pair-name,.pair-title,.pair-legend')];
       return nodes.filter(x=>x.scrollWidth>x.clientWidth+1).map(x=>[x.className,x.scrollWidth-x.clientWidth])
     });
     assert.deepEqual(overflow,[]);
   };
   const count=async sel=>parseInt((await item(sel).innerText()).replaceAll(',','').match(/\d+/)?.[0],10);
   const drill=async(sel,expect)=>{
     const href=await item(sel).getAttribute('href');
     const key=pair();
     await click(sel);await wait('.paper-tools strong');
     assert.equal(await count('.paper-tools strong'),expect,href);
     assert.equal(new URL(page.url()).searchParams.get('kind'),'research');
     await page.goBack();await visible();assert.equal(pair(),key)
   };
   await go('?locate=3145');
   await wait('.pair-open');assert.equal(stats(),0);
   await click('.pair-open');await visible();
   assert(pair().startsWith('3145,'));
   assert.equal(stats(),1);
   assert(!assets.some(s=>/\/papers\.json|\/search\//.test(s)));
   for(const id of pair().endsWith(',3310')?['3387','3310']:['3310']){
     await click('[data-change="1"]');await item('.pair-query input').fill('QA-0'+id);
     await page.keyboard.press('ArrowDown');await page.keyboard.press('Enter');
     await wait('.pair-side[data-event="'+id+'"]');await visible();
     assert.equal(pair(),'3145,'+id);
   }
   assert.equal(stats(),1);
   await click('.pair-all');
   const topics=await page.locator('.pair-row').count();
   assert(topics>6);
   const source=await Promise.all([3145,3310].map(async i=>(await (await page.request.get(new URL('e/'+i+'/papers.json',base).href)).json()).filter(p=>['preprint','article'].includes(p.kind))));
   const values=await page.locator('.pair-row').evaluateAll(rows=>rows.map(r=>[r.dataset.topic,...Array.from(r.querySelectorAll('b')).map(c=>Number(c.textContent.replaceAll(',','')))]));
   for(const [key,...sides] of values)assert.deepEqual(sides,source.map(p=>p.filter(v=>v.tags.includes(key)).length),key);
   await check();
   await drill('.pair-row[data-topic=tsunami] a.pair-0',source[0].filter(p=>p.tags.includes('tsunami')).length);
   assert.equal(await page.locator('.pair-row').count(),topics);
   await drill('.pair-side.pair-1 .pair-metrics a:nth-child(2)',await count('.pair-side.pair-1 .pair-metrics a:nth-child(2) b'));
   await click('[data-change="0"]');
   assert.equal(await item('.pair-pick').getAttribute('data-pick'),'3309');
   await click('[data-pick="3309"]');assert.equal(pair(),'3309,3310');
   await drill('.pair-title a',source[1].filter(p=>p.events.includes(3309)).length);
   assert.equal(stats(),1);
   await click('[data-change="0"]');
   await item('.pair-query input').fill('QA-03310');
   assert.equal(await page.locator('.pair-pick').count(),0);
   await page.keyboard.press('Escape');await visible();
   await page.keyboard.press('Escape');
   await page.waitForFunction(()=>!document.querySelector('dialog').open);
   assert.equal(pair(),null);
   assert.equal(new URL(page.url()).searchParams.get('locate'),'3145');
   await page.goForward();await visible();assert.equal(pair(),'3309,3310');
   assert.equal(assets.filter(s=>!s.includes('.json')).length,1);
   console.log('Passed '+topics+' topic counts, ordinal dates, overlap, request reuse and in-place history.');
   await go('?pair=3145,3310&lang=en');await visible();
   for(const [width,height]of [[320,640],[390,844],[510,690],[610,770],[680,750],[844,390],[1024,820]]){
     await page.setViewportSize({width,height});await check();
     await click('[data-change="1"]');await check();
     await page.keyboard.press('Escape');await visible();
   }
   await go('?pair=3420,3387');await visible();await check();
   const empty=await item('.pair-side.pair-0 .pair-metrics b').innerText();
   if(empty==='0')assert.equal(await page.locator('.pair-row a.pair-0').count(),0);
   await click('.dismiss');await page.waitForFunction(()=>!location.search.includes('pair='));
   await go('?pair=3310,3310');await wait('.pair-open');assert.equal(pair(),null);
   if(local){
     let calls=0;
     await page.route('**/comparison.json*',async r=>{
       if(++calls===1)return r.fulfill({json:{topics:{},shared:{},revision:'unrelated'}});
       if(calls===2)return r.abort();
       return r.continue();
     });
     await go('?pair=3145,3310');
     await click('.pair-error button');await wait('.pair-error');
     await click('.pair-error button');await visible();
     assert.equal(calls,3);
   }
   assert.deepEqual(errors,[]);
   console.log('Passed mobile, English, invalid and empty events'+(local?', mixed-release and offline recovery.':'.'));
 }finally{await browser.close()}
}
verify().catch(err=>{console.error(err);process.exitCode=1});
