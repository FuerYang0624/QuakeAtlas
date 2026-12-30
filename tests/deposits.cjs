/* Run against a built copy. Do not download instrument files. */
'use strict';
const {chromium,webkit}=require('playwright');
const assert=require('node:assert/strict');
const base=process.env.QA_URL||'http://127.0.0.1:8000/';
(async()=>{
 const engine=process.env.QA_ENGINE||'chrome',browser=engine==='webkit'?await webkit.launch():await chromium.launch({channel:engine});
 try{
  for(const [width,language] of [[1280,'en'],[390,'zh'],[320,'zh']]){
   const p=await browser.newPage({locale:language==='en'?'en-US':'zh-CN',viewport:{width,height:840}});
   const errors=[];p.on('pageerror',e=>errors.push(e.message));
   const open=async route=>{await p.goto(base+route,{waitUntil:'domcontentloaded'});};
   const fits=async()=>assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   await open('e/277/?kind=data&repo=PANGAEA&lang='+language+'#catalog');
   const sta=p.locator('#station-number');
   await sta.waitFor();await fits();
   assert.equal(await p.locator('#repository').inputValue(),'PANGAEA');
   assert.match(await p.locator('#geonet').innerText(),/1,?221/);
   assert.match(await p.locator('#geonet a[href*="format=zip"]').getAttribute('href'),/914110\?format=zip$/);
   const csv=await p.request.get(await p.locator('#geonet a[download]').getAttribute('href'));
   const text=await csv.text();
   assert.equal(text.trim().split('\n').length,1222);
   assert.match(text,/GEONET-0015,[^\n]+916228/);
   assert.match(text,/GEONET-3014,[^\n]+box-center[^\n]+917361/);
   await sta.fill('9999');await sta.press('Enter');
   assert.ok((await p.locator('#geonet [role=status]').textContent()).length>0);
   await sta.fill('15');await sta.press('Enter');
   await p.waitForSelector('dialog[open] .doi-line');
   assert.match(await p.locator('dialog[open] .doi-line').innerText(),/916228/);
   await p.keyboard.press('Escape');await p.waitForSelector('dialog[open]',{state:'hidden'});
   await p.locator('#geonet nav a[data-act="paper"]').click();
   await p.waitForSelector('dialog[open] .doi-line');
   assert.match(await p.locator('dialog[open] .doi-line').innerText(),/914110/);
   assert.match(await p.locator('dialog[open] .caution').first().innerText(),/Collection/);
   await p.keyboard.press('Escape');await p.waitForSelector('dialog[open]',{state:'hidden'});
   await open('?tab=library&kind=data&repo=Zenodo&lang='+language);
   const repo=p.locator('#repository');await repo.waitFor();
   assert.equal(await repo.inputValue(),'Zenodo');await fits();
   await repo.selectOption('GFZ Data Services');await fits();
   assert.equal(new URL(p.url()).searchParams.get('repo'),'GFZ Data Services');
   await p.reload({waitUntil:'domcontentloaded'});await repo.waitFor();
   assert.equal(await repo.inputValue(),'GFZ Data Services');
   await p.locator('[data-act=kind][data-value=article]').first().click();
   assert.equal(new URL(p.url()).searchParams.has('repo'),false);
   await open('?tab=library&paper=10.5281%2Fzenodo.17885493');
   await p.waitForSelector('dialog[open] .doi-line');
   const body=await p.locator('dialog[open]').innerText();
   assert.match(body,/1788549[34]/);
   assert.equal(await p.locator('dialog[open] a[href*="17885493"]').count()>0,true);
   await fits();assert.deepEqual(errors,[]);await p.close();
   console.log('Repository filters, version DOI, station and series passed',width,language);
  }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
