/* Exercise release and error handling using local browser fixtures only. */
'use strict';
const assert=require('node:assert/strict');
const {chromium}=require('playwright');
const base=process.env.QA_URL||'http://127.0.0.1:8000/';
const url=p=>new URL(p,base).href;

async function run(){
 const browser=await chromium.launch({channel:process.env.QA_CHANNEL||'chrome',headless:true});
 const errors=[];
 try{
  const page=await browser.newPage({locale:'zh-CN',viewport:{width:1300,height:930},reducedMotion:'reduce'});
  page.setDefaultTimeout(7000);
  page.on('pageerror',e=>errors.push(e.message));
  const original=await (await page.request.get(url('catalog.json'))).json();
  const {meta,events}=original;
  const stamp=new Date(Date.parse(meta.at)+3600000).toISOString();
  const sample={...events[0],z:'Test Event',u:stamp.slice(0,10),d:stamp.slice(0,10),m:7.8,mt:'Mw',i:998877};
  const fresh={...meta,at:stamp,revision:'fixture-index',events:events.length+1};
  let next=fresh,checks=0,active=false;
  await page.route(url('meta.json'),route=>{checks++;return route.fulfill({json:next})});
  await page.route(url('catalog.json'),route=>route.fulfill({json:active?{meta:fresh,events:[sample,...events]}:original}));
  await page.addInitScript(()=>{
    const interval=window.setInterval,now=Date.now;
    let time=0;
    Date.now=()=>now()+time;
    window.setInterval=(fn,ms,...args)=>{
      if(ms===600000){window.stepCheck=async minutes=>{time+=minutes*60000;await fn()};return 0}
      return interval(fn,ms,...args)
    };
  });
  const step=async (minutes=10)=>page.evaluate(m=>window.stepCheck(m),minutes);
  const goto=async path=>{
    active=false;await page.goto(url(path),{waitUntil:'networkidle'});
    await page.waitForSelector('h1');active=true;
  };
  const text=q=>page.locator(q).first().innerText();
  const count=q=>page.locator(q).count();
  await goto('');
  await step(3);assert.equal(checks,0);
  await step(7);
  assert.equal(await text('.quick-item b'),'Test Event');
  assert.equal(await text('.event-row h3'),'Test Event');
  assert.equal(await count('#new-index'),0);
  assert.equal(await text('.metrics strong'),fresh.events.toLocaleString('en-US'));
  await step();
  assert.equal(await count('#new-index'),0);
  console.log('Passed hourly snapshot adoption and client check throttling');
  await goto('');
  await page.fill('#q','QA-03145');
  await page.keyboard.press('Enter');
  await page.locator('#q').focus();
  const before=await page.evaluate(()=>({top:scrollY,url:location.href,value:document.activeElement.value}));
  await step();
  const after=await page.evaluate(()=>({top:scrollY,url:location.href,value:document.activeElement.value}));
  assert.deepEqual(after,before);
  assert.equal(await text('.quick-item b'),'Test Event');
  assert.equal(await count('#new-index'),1);
  assert.equal(await count('.event-row'),1);
  await page.click('#new-index .square');await step();assert.equal(await count('#new-index'),0);
  console.log('Passed preserved search, URL, scroll, quick links and dismissal');
  await goto('e/3145/');
  await page.locator('.paper h3 a').first().click();
  await page.waitForSelector('.paper-dialog');
  const studyURL=page.url(),heading=await text('#dialog-title');
  await step();assert.equal(await count('#new-index'),1);
  assert.equal(await text('#dialog-title'),heading);
  assert.equal(page.url(),studyURL);
  assert.equal(await count('dialog[open]'),1);
  console.log('Passed reading position and paper identity on release');
  next={...fresh,revision:'different-revision'};
  await goto('');await step();
  assert.notEqual(await text('.quick-item b'),'Test Event');
  assert.equal(await count('#new-index'),1);
  next={...fresh,version:'different-assets'};
  await goto('');await step();
  assert.notEqual(await text('.event-row h3'),'Test Event');
  assert.equal(await count('#new-index'),1);
  next={...meta,at:stamp};
  await goto('');await step();
  assert.equal(await count('#new-index'),0);
  assert.equal(await page.locator('.brief-sync time').first().getAttribute('datetime'),stamp);
  console.log('Passed partial deployment, code release and unchanged-data checks');
  // Hold all large blocks until after the user has made a selection.
  let release;
  const gate=new Promise(resolve=>{release=resolve});
  const pause=async route=>{await gate;await route.continue()};
  await page.route('**/search/*.json',pause);
  active=false;
  await page.goto(url('?tab=library'),{waitUntil:'domcontentloaded'});
  await page.locator('.paper').first().waitFor();
  assert.equal(await count('.index-progress'),1);
  assert.equal(await count('.paper'),12);
  await page.locator('.pick-journal').click();
  await page.fill('#journal-q','GRL');
  const n=await text('#journal-list td:last-child');
  await page.keyboard.press('Enter');
  assert.equal(await count('.paper'),0);
  assert.equal(new URL(page.url()).searchParams.get('journal'),'Geophysical Research Letters');
  release();
  await page.locator('.paper-tools').waitFor();
  assert((await text('.paper-tools strong')).startsWith(n));
  assert.equal(await text('.paper .venue'),'Geophysical Research Letters');
  assert.equal(await count('dialog[open]'),0);
  await page.unroute('**/search/*.json',pause);
  console.log('Passed slow-network title selection before any index shard is available');
  await page.route(url('metrics/journals.json'),route=>route.fulfill({status:503,body:'test offline'}));
  await goto('?tab=library&kind=article&jcr=1&journal=Geophysical+Research+Letters&sort=impact');
  assert.equal(await count('.metric-recovery'),1);
  assert.equal(await count('.paper'),0);
  await page.click('[data-act=skip-metrics]');
  assert.equal(await text('.paper .venue'),'Geophysical Research Letters');
  assert.equal(await count('.rank-set'),0);
  await page.click('.pick-journal');
  assert.equal(await count('#choose-jcr'),0);
  await page.fill('#journal-q','GRL');
  assert.equal(await count('[data-pick]'),1);
  assert.deepEqual(errors,[]);
  console.log('Passed failure recovery when the metric dataset is unavailable');
 }finally{await browser.close()}
}
run().catch(error=>{console.error(error.message,error.stack);process.exitCode=1});
