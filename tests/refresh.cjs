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
  const sample={...events[0],z:'Test Event',u:stamp.slice(0,10),d:stamp.slice(0,10),m:7.8,mt:'Mw',i:998877,s:'fixture',pubDays:Array(120).fill(Math.floor(Date.parse(stamp)/86400000))};
  const fresh={...meta,at:stamp,revision:'fixture-index',events:events.length+1};
  let next=fresh,checks=0,active=false;
  let offline=true;
  const wire=[];
  await page.route('https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_day.geojson',route=>{
    wire.push(route.request().headers().referer);
    if(offline)return route.abort();
    const now=Date.now();
    return route.fulfill({headers:{'access-control-allow-origin':'*'},json:{
     type:'FeatureCollection',metadata:{generated:now,status:200},features:[
       {id:'testa001',properties:{place:'Synthetic <em>event</em>',type:'earthquake',time:now-60000,mag:7.4},geometry:{type:'Point',coordinates:[169,29,30]}},
       {id:'us6000qw60',properties:{place:'Known',type:'earthquake',time:now-62000,mag:8.8,status:'reviewed'},geometry:{type:'Point',coordinates:[160,52,35]}}
     ]}});
  });
  await page.route(/\/4\.5_(week|month)\.geojson$/,route=>{
    const week=route.request().url().includes('week');
    const now=Date.now(),days=week?4:19;
    return route.fulfill({headers:{'access-control-allow-origin':'*'},json:{
     type:'FeatureCollection',metadata:{generated:now,status:200},features:[
       {id:week?'midweek':'midmonth',properties:{place:week?'Week':'Month',type:'earthquake',time:now-days*86400000,mag:5},geometry:{type:'Point',coordinates:[169,29,30]}}
     ]}});
  });
  await page.route('**/release.json?*',route=>{checks++;return route.fulfill({json:{at:next.at,revision:next.revision,version:next.version}})});
  await page.route('**/meta.json?*',route=>route.fulfill({json:next}));
  await page.route('**/catalog.json?*',route=>route.fulfill({json:active?{meta:fresh,events:[sample,...events]}:original}));
  await page.route(url('catalog.json'),route=>route.fulfill({json:active?{meta:fresh,events:[sample,...events]}:original}));
  await page.addInitScript(()=>{
    const interval=window.setInterval,now=Date.now;
    let time=0;
    Date.now=()=>now()+time;
    window.setInterval=(fn,ms,...args)=>{
      if(ms===60000){window.stepCheck=async minutes=>{time+=minutes*60000;await fn()};return 0}
      return interval(fn,ms,...args)
    };
  });
  const step=async (minutes=1)=>page.evaluate(m=>window.stepCheck(m),minutes);
  const goto=async path=>{
    active=false;await page.goto(url(path),{waitUntil:'networkidle'});
    await page.waitForSelector('h1');active=true;
  };
  const text=q=>page.locator(q).first().innerText();
  const count=q=>page.locator(q).count();
  await goto('');
  await step(.1);assert.equal(checks,0);
  await step(.9);assert.equal(checks,1);
  assert.equal(await text('.quick-item b'),'Test Event');
  assert.equal(await text('.event-row h3'),'Test Event');
  assert.equal(await count('#new-index'),0);
  assert.equal(await text('.metrics strong'),fresh.events.toLocaleString('en-US'));
  await step();
  assert.equal(await count('#new-index'),0);
  console.log('Passed 60s foreground snapshot adoption and client check throttling');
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
  await goto('');
  await page.waitForSelector('.latest-title');
  assert.equal(await count('.latest-title'),24);
  assert.equal(await count('[data-act=changes][data-value=updates]'),0);
  assert.equal(await count('#latest-quake .quake-one'),1);
  await page.locator('#catalog').evaluate(el=>el.scrollIntoView({block:'start',behavior:'instant'}));
  await page.waitForTimeout(150);
  const documentTop=await page.evaluate(()=>scrollY);
  assert(documentTop>100);
  for(const pane of ['#catalog .result-list','#recent-feed']){
    const region=page.locator(pane),box=await region.boundingBox();
    await page.mouse.move(box.x+40,box.y+105);
    await page.mouse.wheel(0,172);
    await page.waitForFunction(q=>document.querySelector(q).scrollTop>40,pane);
    assert.equal(await page.evaluate(()=>scrollY),documentTop);
    await region.evaluate(el=>el.scrollTop=el.scrollHeight);
    await page.waitForTimeout(120);
    await page.mouse.wheel(0,410);
    await page.waitForTimeout(140);
    assert.equal(await page.evaluate(()=>scrollY),documentTop,'Scroll leaked from '+pane);
  }
  await page.mouse.move(6,390);await page.mouse.wheel(0,-120);
  await page.waitForFunction(y=>scrollY<y,documentTop);
  await page.click('[data-act=open-wire]');
  await page.locator('[data-act=live-retry]').waitFor();
  assert(await count('.event-row')>0);
  offline=false;
  await page.click('[data-act=live-retry]');
  await page.locator('.wire-row').first().waitFor();
  assert.equal(await count('.wire-entry em'),0);
  assert.match(await text('.wire-entry'),/Synthetic <em>event/);
  assert.equal(await count('.wire-entry a[href*="/e/3145/"]'),1);
  assert.equal(await count('.wire-row'),2);
  assert(wire.length>=2&&wire.every(h=>!h));
  assert.equal(await count('[data-value=live].strong-day'),1);
  assert.equal(await text('.metrics strong'),meta.events.toLocaleString('en-US'));
  for(const [days,id] of [[7,'midweek'],[30,'midmonth'],[1,'testa001']]){
   await page.click('[data-act=wire-period][data-value="'+days+'"]');
   await page.locator('[data-wire="'+id+'"]').waitFor();
   assert.equal(await count('.wire-row'),days===1?2:1);
  }
  await page.click('[data-act=changes][data-value=latest]');
  assert(await page.locator('#recent-feed').evaluate(el=>el.scrollTop>40));
  console.log('Passed isolated scrolling, outer scroll, latest papers, USGS periods, offline recovery, ID association and no-referrer checks');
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
  next={...meta,at:stamp,added:0,probes:{...meta.probes,journals:stamp}};
  await goto('');await step();
  assert.equal(await count('#new-index'),0);
  assert.equal(await page.locator('.brief-sync time').first().getAttribute('datetime'),stamp);
  await goto('?tab=about#checks');await step();
  assert.equal(await page.locator('.probe-lead time').getAttribute('datetime'),stamp);
  assert.equal(await page.locator('.probe-lead b').innerText(),'0');
  assert.equal(await page.locator('.probe-rows time').first().getAttribute('datetime'),stamp);
  assert.equal(await count('#new-index'),0);
  console.log('Passed partial deployment, code release and unchanged-data checks');
  // A new source title can change indicators without requiring new scripts.
  const titles=await (await page.request.get(url('metrics/journals.json'))).json();
  const latest=await (await page.request.get(url('recent.json'))).json();
  const grl={...latest[0],kind:'article',journal:'Geophysical Research Letters'};
  const oldKey=fresh.journalKey;
  fresh.journalKey='fixture-titles';
  next=fresh;
  const revised=t=>url('metrics/journals.json?rev='+t);
  await page.route(url('recent.json'),r=>r.fulfill({json:[grl]}));
  await page.route('**/recent.json?*',r=>r.fulfill({json:[grl]}));
  await page.route(url('metrics/journals.json'),r=>r.fulfill({json:{...titles,journals:{}}}));
  let delayed=true;
  await page.route(revised(fresh.journalKey),r=>r.fulfill({json:delayed?titles:{...titles,catalogue:fresh.journalKey}}));
  await goto('');
  assert.equal(await count('.rail .rank-set'),0);
  await step();
  assert.equal(await text('.event-row h3'),'Test Event');
  assert.equal(await count('.rail .rank-set'),0);
  delayed=false;
  await step();
  assert.equal(await text('.rail .rank-set .rank-jcr'),'JCR Q1');
  await goto('');await step();
  assert.equal(await text('.rail .rank-set .rank-if'),'IF 5.0');
  assert.equal(await count('#new-index'),0);
  await page.unroute(url('recent.json'));
  await page.unroute('**/recent.json?*');
  await page.unroute(url('metrics/journals.json'));
  await page.unroute(revised(fresh.journalKey));
  fresh.journalKey=oldKey;
  console.log('Passed journal-only data changes, mixed-release safeguards and background recovery');
  // Browsing the journal table must not require a full-library download.
  const blocks=()=>page.evaluate(()=>performance.getEntriesByType('resource')
     .map(r=>new URL(r.name).pathname).filter(p=>/\/(?:by-journal|search)\//.test(p)));
  await goto('?tab=library#journals');
  assert.deepEqual(await blocks(),[]);
  await page.fill('#journal-q','GRL');
  const total=await text('#journal-list td:last-child');
  await page.keyboard.press('Enter');
  await page.locator('.paper-tools').waitFor();
  assert.equal(await text('.paper .venue'),'Geophysical Research Letters');
  assert((await text('.paper-tools strong')).startsWith(total));
  const loaded=await blocks();
  assert(loaded.length>0&&loaded.every(p=>p.includes('/by-journal/')));
  const sharedTitle=page.url();
  await page.locator('.pick-journal').click();
  await page.fill('#journal-q','GJI');
  await page.keyboard.press('Enter');
  await page.waitForFunction(()=>document.querySelector('.paper .venue')?.innerText==='Geophysical Journal International');
  assert((await blocks()).every(p=>p.includes('/by-journal/')));
  await goto(sharedTitle);
  assert.equal(await text('.paper .venue'),'Geophysical Research Letters');
  assert((await blocks()).every(p=>p.includes('/by-journal/')));
  await page.locator('[data-act=clear-journal]').click();
  await page.locator('.paper-tools').waitFor();
  assert((await blocks()).some(p=>p.includes('/search/')));
  await goto('?tab=library#journals');
  await page.keyboard.press('Escape');
  await page.locator('.paper-tools').waitFor();
  assert.equal(await count('dialog[open]'),0);
  assert((await blocks()).some(p=>p.includes('/search/')));
  console.log('Passed light journal browsing, per-title shares, title switching, clearing and Esc');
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
  console.log('Passed failure recovery when the metric dataset is unavailable');
  const map=await browser.newPage({locale:'zh-CN',viewport:{width:1320,height:850},reducedMotion:'reduce'});
  map.setDefaultTimeout(8000);
  map.on('pageerror',e=>errors.push(e.message));
  let connected=false,firstTile,baseLoaded=false;
  const requests=[];
  await map.route('**/relief.webp*',r=>{
    if(!connected)return r.abort();
    baseLoaded=true;return r.continue();
  });
  await map.route('**/terrain/*.webp*',r=>{
    const id=r.request().url();
    requests.push(id);firstTile??=id;
    return connected||firstTile===id?r.continue():r.abort();
  });
  await map.goto(url('?locate=3310'),{waitUntil:'networkidle'});
  await map.click('[data-act=map]');
  await map.click('[data-map=centre]');
  await map.waitForFunction(()=>document.querySelector('#atlas-detail').textContent==='局部 1′');
  await map.waitForLoadState('networkidle');
  const view=()=>map.evaluate(()=>({...document.querySelector('#world-map canvas').dataset,
    picked:document.querySelector('.map-label.picked')?.dataset.tag}));
  const at=await view();
  assert.equal(at.picked,'3310');
  assert(requests.length>1);
  connected=true;
  await map.evaluate(()=>window.dispatchEvent(new Event('online')));
  await map.waitForFunction(()=>document.querySelector('#atlas-detail').textContent==='1′');
  assert(baseLoaded);
  assert.equal(requests.filter(id=>id===firstTile).length,1);
  assert.deepEqual(await view(),at);
  assert.deepEqual(errors,[]);
  console.log('Passed relief reconnection with camera, selected label and loaded tiles preserved');
 }finally{await browser.close()}
}
run().catch(error=>{console.error(error.message,error.stack);process.exitCode=1});
