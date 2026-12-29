/* Run on a locally built site using QA_URL=http://127.0.0.1:8000/ node tests/navigation.cjs.
 * Public smoke runs skip simulated network failures and use the real site. */
'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const base=process.env.QA_URL||'http://127.0.0.1:8000/';
const local=['localhost','127.0.0.1'].includes(new URL(base).hostname);
const url=s=>new URL(s,base).href;
async function verify(){
 const browser=await chromium.launch({channel:process.env.QA_CHANNEL||'chrome',headless:true});
 const errors=[];
 try{
  const context=await browser.newContext({locale:'zh-CN',viewport:{width:1450,height:860},reducedMotion:'reduce'});
  const page=await context.newPage();
  page.setDefaultTimeout(local?9000:70000);
  const data=[];
  const icons=()=>page.locator('link[rel=icon]').evaluate(n=>n.href.split('?')[0]);
  page.on('pageerror',err=>errors.push(err.message));
  page.on('request',r=>{if(r.resourceType()==='document'||r.url().includes('.json'))data.push(r.url())});
  const click=q=>page.locator(q).first().click();
  const wait=q=>page.locator(q).first().waitFor();
  const get=q=>page.locator(q).first().innerText();
  const same=async s=>page.waitForFunction(text=>document.querySelector('h1')?.innerText.includes(text),s);
  const count=path=>data.filter(a=>a===url(path)).length;
  const home='地震与海啸文献库';
  const nav=k=>'nav a[href="'+url(k==='home'?'':k==='weekly'?'weekly/':'?tab='+k)+'"]';
  const back=async()=>{await page.evaluate(()=>history.back())};
  const next=async()=>{await page.evaluate(()=>history.forward())};
  await page.goto(base,{waitUntil:'domcontentloaded'});
  await wait('.latest-title');
  await page.evaluate(()=>{
    window.vacant=0;window.seenReload=false;
    const main=document.querySelector('#main');
    const inspect=()=>{
     if(!main.querySelector('h1'))window.vacant++;
     if(main.textContent.includes('重新加载')||main.querySelector('.loading-site,.first-paint'))window.seenReload=true;
    };
    new MutationObserver(inspect).observe(main,{subtree:true,childList:true});
    inspect()
  });
  await page.fill('#q','QA-03387');await page.keyboard.press('Enter');
  await wait('.ev-link[href*="/3387/"]');
  await click('.ev-link');
  await wait('.hero-pin[href*="/3387/"]');
  assert.equal(new URL(page.url()).searchParams.get('locate'),'3387');
  assert.equal(await page.locator('.ev-lead').count(),0);
  const from=page.url(),top=await page.evaluate(()=>scrollY);
  await click('.event-open');await same('巴青');
  assert.equal(await icons(),url('mark.svg'));
  const csb='.paper:has([data-key="10.1360/csb-2026-1675"])';
  assert.match(await get(csb+' .venue'),/科学通报/);
  assert.match(await get(csb+' .rank-cas'),/1区/);
  assert.equal(await get(csb+' .rank-jcr'),'JCR Q3');
  assert.equal(await get(csb+' .rank-if'),'IF 1.2');
  const whu='.paper:has([data-key="10.13203/j.whugis20260418"])';
  assert.match(await get(whu+' .rank-cscd'),/CSCD 核心/);
  assert.match(await get(whu+' .rank-vip'),/维普影响因子 2.819/);
  assert.equal(await page.locator(whu+' :is(.rank-jcr,.rank-if,.rank-cas)').count(),0);
  await click(whu+' .rank-set');
  assert.match(await get('#modal'),/1671-8860/);
  await page.keyboard.press('Escape');
  await click(csb+' .rank-set');assert.match(await get('#modal'),/0023-074X/);
  await page.keyboard.press('Escape');await page.waitForFunction(()=>!document.querySelector('dialog').open);
  await click(csb+' h3 a');await wait('.paper-dialog');
  assert.match(await get('.paper-dialog .rank-set, .dialog-bar .rank-set'),/1\.2/);
  await click('.note-switch [data-value="en"]');
  assert.equal(await page.locator('.note-summary [data-lang="zh"]:visible').count(),0);
  assert.equal(await page.locator('.note-summary [data-lang="en"]:visible').count(),1);
  assert.equal(await page.evaluate(()=>JSON.parse(localStorage.getItem('qa.noteView'))),'en');
  await click('.note-switch [data-value="both"]');
  assert.equal(await page.locator('.note-summary [data-lang]:visible').count(),2);
  await back();await page.waitForFunction(()=>!document.querySelector('dialog').open);
  await back();await same(home);
  assert.equal(page.url(),from);
  assert.equal(await page.inputValue('#q'),'QA-03387');
  assert(Math.abs(await page.evaluate(()=>scrollY)-top)<5,'lost list position');
  await next();await same('巴青');
  await click('.crumb a');await same(home);
  assert.equal(page.url(),from);
  assert(Math.abs(await page.evaluate(()=>scrollY)-top)<5,'breadcrumb lost position');
  await next();await same('巴青');
  await click(nav('weekly'));await wait('#week-end');
  assert.equal(await icons(),url('mark.svg'));
  await click('.week-tabs a:nth-child(2)');
  await page.waitForFunction(()=>location.search.includes('scope=core'));
  await click(nav('shelf'));await same('我的关注');
  await click(nav('about'));await wait('#journal-metrics');
  if(await page.locator('.reading-check').count()){
    await click('.reading-check summary');assert.match(await get('.reading-check'),/Qwen3-4B/);
  }
  await click(nav('home'));await same(home);
  await click('[data-act="lang"]');await same('Earthquake');
  await click('[data-act="lang"]');await same(home);
  await click(nav('library'));await wait('.paper-tools');
  const full=data.filter(v=>v.includes('/search/')).length;
  assert(full>0);
  await click(nav('home'));await same(home);
  await click(nav('library'));await wait('.paper-tools');
  assert.equal(data.filter(v=>v.includes('/search/')).length,full,'downloaded index twice');
  await click('.pick-journal');await page.fill('#journal-q','0023-074X');
  await page.keyboard.press('Enter');await wait('.active-journal');
  assert.equal(await get('.paper .rank-if'),'IF 1.2');
  await click('.paper .rank-set');await click('.journal-detail .primary-button');
  await page.waitForFunction(()=>!document.querySelector('dialog').open);
  await click(nav('home'));await same(home);
  assert.equal(count('catalog.json'),1);
  assert.equal(count('metrics/journals.json'),1);
  assert.equal(count('recent.json'),1);
  assert.equal(count('e/3387/info.json'),1);
  assert.equal(count('e/3387/papers.json'),1);
  assert.equal(count('weekly/dates.json'),1);
  if(local){
    let unblock;
    const delay=new Promise(done=>unblock=done);
    await page.route(url('e/3145/info.json'),async r=>{await delay;await r.continue()});
    await page.fill('#q','QA-03145');await page.keyboard.press('Enter');
    await wait('.ev-link[href*="/3145/"]');
    const delayed=page.waitForRequest(url('e/3145/info.json'));
    await click('.event-open');await delayed;
    await page.waitForTimeout(250);
    assert.equal(await get('h1'),home);
    await click(nav('weekly'));await wait('#week-end');
  assert.equal(await icons(),url('mark.svg'));unblock();
    await page.waitForTimeout(400);
    assert.equal(await page.locator('#week-end').count(),1,'outdated response replaced the week');
    await click(nav('home'));await same(home);
    await page.route(url('e/3144/info.json'),r=>r.abort('failed'));
    await page.fill('#q','QA-03144');await page.keyboard.press('Enter');
    await click('.event-open[href*="/3144/"]');await wait('#toast.on');
    assert.equal(await get('h1'),home);
    await page.unroute(url('e/3144/info.json'));
    await click('.event-open');await wait('.ev-lead');
  }
  const status=await page.evaluate(()=>({empty:window.vacant,reload:window.seenReload,docs:performance.getEntriesByType('navigation').length}));
  assert.deepEqual(status,{empty:0,reload:false,docs:1});
  assert.deepEqual(errors,[]);
  assert.equal(data.filter(s=>!s.includes('.json')).length,1);
  console.log('Passed single-document navigation, Baqing ISSN, labels, history, journal shortcuts, weekly, saved and language.',status);
  if(local)console.log('Passed delayed route cancellation, error and recovery.');
 }catch(err){console.error(errors);throw err}
 finally{await browser.close()}
}
verify().catch(err=>{console.error(err);process.exitCode=1});
