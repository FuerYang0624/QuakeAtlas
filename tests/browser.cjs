/* Optional end-to-end smoke checks. Requires Playwright and a built, served site.
 * QA_URL=http://127.0.0.1:8000/ node tests/browser.cjs
 * This opens an isolated browser. All changes are local to that browser.
 */
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
const {chromium}=require('playwright');
const base=process.env.QA_URL||'http://127.0.0.1:8000/';
const D=require('../site/discovery.js');
const GRL='Geophysical Research Letters';

async function smoke(){
 const browser=await chromium.launch({channel:process.env.QA_CHANNEL||'chrome',headless:true});
 const errors=[];
 const context=await browser.newContext({locale:'zh-CN',reducedMotion:'reduce',viewport:{width:1400,height:970}});
 const page=await context.newPage();
 page.setDefaultTimeout(15000);
 page.on('pageerror',error=>errors.push(error.message));
 const one=s=>page.locator(s).first(),click=s=>one(s).click();
 const get=s=>one(s).textContent();
 const goto=async (path,selector)=>{
   await page.goto(new URL(path,base).href,{waitUntil:'domcontentloaded'});
   await one(selector).waitFor({state:'visible'});
 };
 const query=k=>new URL(page.url()).searchParams.get(k);
 const count=async()=>parseInt((await get('.paper-tools strong')).replaceAll(',',''),10);
 const download=async selector=>{
   const [file]=await Promise.all([page.waitForEvent('download'),click(selector)]);
   return fs.readFile(await file.path(),'utf8');
 };
 const close=async()=>{
   await page.keyboard.press('Escape');
   await page.waitForFunction(()=>!document.querySelector('dialog').open);
 };
 const checkAll=async (selector,test)=>{
   const texts=await page.locator(selector).allTextContents();
   assert(texts.length>0&&texts.every(test),JSON.stringify(texts));
 };
 try{
   await goto('','.event-row');
   const catalog=await (await context.request.get(new URL('catalog.json',base).href)).json();
   for(const min of [6.5,7]){
     await click('[data-act="quick"][data-value="'+min+'"]');
     const expected=D.researchFocus(catalog.events,catalog.meta.at,min).map(e=>e.i);
     const shown=await page.locator('.quick-item').evaluateAll(items=>items.map(el=>Number(el.dataset.id)));
     assert.deepEqual(shown,expected);
     assert.equal(query('quick'),min===7?'7':null);
     if(shown.length>1){
       await page.locator('.quick-item').nth(1).hover();
       await page.waitForFunction(id=>document.querySelector('.hero-pin')?.href.endsWith('/e/'+id+'/'),shown[1]);
     }
   }
   await click('.quick-info');
   assert.match(await get('#modal'),/120/);
   await close();
   await click('[data-act="map"]');await one('#world-map canvas').waitFor();await close();
   assert.equal(await page.locator('#head [data-act="rss"], #head .author-home').count(),0);
   const homepage='https://fueryang0624.github.io/';
   assert.equal(await one('#foot .author-home').getAttribute('href'),homepage);
   assert.equal(await one('#foot .author-home').getAttribute('target'),'_blank');
   assert.equal(await page.locator('#foot [data-act="rss"]').count(),1);
   await page.locator('#head .lang').blur();
   await page.locator('body').press('/');
   assert(await page.locator('#q').evaluate(el=>el===document.activeElement));
   await page.fill('#q','QA-03145');
   await page.keyboard.press('Enter');
   assert.equal(await page.locator('.event-row').count(),1);
   assert((await one('.ev-link').getAttribute('href')).endsWith('/e/3145/'));
   console.log('Passed quick access, projection, map, keyboard and ID search');
   await goto('?tab=library&kind=research#journals','.journal-picker');
   const popular=await get('#journal-list [data-pick]');
   await page.fill('#journal-q','0253-4967');
   assert.match(await get('#journal-list [data-pick]'),/地震地质/);
   await page.fill('#journal-q','Nature');
   assert.equal(await get('#journal-list [data-pick]'),'Nature');
   await click('#journal-reset');
   assert.equal(await page.locator('#journal-list tr').count(),36);
   await click('#journal-more');
   assert.equal(await page.locator('#journal-list tr').count(),72);
   await click('[data-column=impact]');
   assert.equal(await one('[data-column=impact]').evaluate(n=>n.parentElement.ariaSort),'descending');
   const firstIF=Number(await get('#journal-list .rank-if'));
   await click('[data-column=impact]');
   assert(firstIF>parseFloat((await get('#journal-list .rank-if')).replace('<','')));
   await click('[data-column=journal]');
   assert.equal(await one('[data-column=journal]').evaluate(n=>n.parentElement.ariaSort),'ascending');
   await page.fill('#journal-q','zzz no such journal 101917');
   assert(await one('#journal-apply').isDisabled());
   assert.equal(await page.locator('[data-pick]').count(),0);
   await click('#journal-reset');
   assert.equal(await page.locator('.journal-shortcuts button').count(),3);
   const pnas='Proceedings of the National Academy of Sciences';
   for(const [code,title] of [['PNAS',pnas],['美国科学院院刊',pnas],['0027-8424',pnas],['1091-6490',pnas],
     ['EPSL','Earth and Planetary Science Letters'],['GJI','Geophysical Journal International'],['EPS','Earth, Planets and Space'],
     ['ERA','Earthquake Research Advances'],['《中国地震》','中国地震']]){
     await page.fill('#journal-q',code);
     assert.equal(await get('[data-pick="0"]'),title);
     assert.equal(await page.locator('[data-pick]').count(),1);
     assert(await one('#journal-apply').isEnabled());
   }
   await page.fill('#journal-q','JGR');
   assert(await page.locator('[data-pick]').count()>1);
   assert(await one('#journal-apply').isDisabled());
   for(const name of ['ISSN：0094-8276','E-ISSN 1944-8007','0094-8276','19448007','GRL']){
     await page.fill('#journal-q',name);
     assert.equal(await get('[data-pick="0"]'),GRL);
     assert.equal(await page.locator('[data-pick]').count(),1);
   }
   const expectedGRL=Number((await get('#journal-list td:last-child')).replaceAll(',',''));
   await page.keyboard.press('Enter');
   assert.equal(query('journal'),GRL);assert.equal(await page.locator('dialog[open]').count(),0);
   assert.equal(query('kind'),'article');
   assert.equal(await count(),expectedGRL);
   const grlRIS=await download('[data-act=risall]');
   assert.equal(grlRIS.split(/\r?\n/).filter(line=>line==='T2  - '+GRL).length,expectedGRL);
   await checkAll('.paper .venue',v=>v===GRL);
   await click('.paper .rank-set');
   assert.match(await get('#modal'),/0094-8276/);
   assert.match(await get('#modal'),/ShowJCR/);
   await close();
   await click('.paper h3 a');
   await one('#modal.reading').waitFor();
   assert(query('paper'));
   await click('[data-act="note-ranks"]');
   assert(await page.locator('#journal-detail').evaluate(el=>el.open));
   assert.match(await get('#journal-detail'),/Geosciences|Geophysics/i);
   await close();
   assert.equal(query('paper'),null);
   assert.equal(query('journal'),GRL);assert.equal(await page.locator('dialog[open]').count(),0);
   await click('[data-act="clear-journal"]');
   assert.equal(query('journal'),null);
   await page.selectOption('#sort','impact');
   const values=(await page.locator('.paper .rank-if').allTextContents()).map(x=>Number(x.replace('IF ','')));
   assert.equal(values[0],firstIF);
   assert(values.every((v,i)=>!i||v<=values[i-1]));
   await page.selectOption('#sort','volume');
   await checkAll('.paper .venue',v=>v===popular);
   await page.selectOption('#sort','journal');
   const first=await get('.paper .venue');assert(first);
   await click('.pick-journal');
   await page.selectOption('#choose-cas','2');
   await page.selectOption('#choose-jcr','1');
   const n=parseInt((await get('#journal-apply')).replace(/\D/g,''),10);
   await click('#journal-apply');
   assert.equal(query('cas'),'2');assert.equal(query('jcr'),'1');assert.equal(await count(),n);
   await checkAll('.paper .rank-jcr',v=>v.startsWith('JCR Q1'));
   await checkAll('.paper .rank-cas',v=>v==='中科院 2区');
   await page.reload();await one('.paper').waitFor();
   assert.equal(await count(),n);
   await click('[data-act="kind"][data-value="preprint"]');
   assert.equal(query('cas'),null);assert.equal(query('jcr'),null);assert.equal(query('sort'),null);
   assert.equal(await page.locator('.paper .rank-set').count(),0);
   await click('[data-act="reset"]');
   await page.fill('#q','0094-8276');await page.keyboard.press('Enter');
   assert.equal(await count(),expectedGRL);
   await click('.paper a.venue');assert.equal(query('journal'),GRL);assert.equal(await page.locator('dialog[open]').count(),0);
   console.log('Passed title, ISSN, acronym, paper, CAS, JCR, IF, URL restore and non-journal checks');
   await goto('?tab=library&q=PNAS','.scope-strip');
   assert.equal(await count(),catalog.meta.priority.pnas.papers);
   assert.match(await one('.serial-feed').getAttribute('href'),/journals\/pnas\.xml$/);
   await click('[data-act="study-scope"][data-value="subject"]');
   assert.equal(query('evidence'),'subject');
   assert.equal(await count(),catalog.meta.priority.pnas.papers-catalog.meta.priority.pnas.linked);
   await checkAll('.paper .venue',s=>s===catalog.meta.priority.pnas.journal);
   await goto('?tab=about#checks','.serial-audit');
   assert.equal(await one('.about-credit .author-home').getAttribute('href'),homepage);
   assert.equal(await one('.probe-lead time').getAttribute('datetime'),catalog.meta.at);
   assert.equal(await page.locator('.probe-rows time').count(),Object.keys(catalog.meta.probes||{}).length);
   if(catalog.meta.readingQuality&&catalog.meta.ai?.at){
     await click('.reading-check summary');
     const qa=await get('.reading-audit');
     assert(qa.replaceAll(',','').includes(String(catalog.meta.readingQuality.checked)));
     await click('.reading-check summary');
     const doi='10.1093/gji/ggag547';
     await goto('e/3418/?paper='+encodeURIComponent(doi),'dialog[open]');
     assert.equal(query('tab'),'library');assert.equal(query('q'),doi);assert.equal(query('paper'),doi);
     const note=await get('dialog[open]');
     assert(note.includes('北海道北部')&&note.includes('Northern Hokkaido')&&!note.includes('千岛群岛'));
     await close();
     assert.equal(query('paper'),null);
     await page.reload({waitUntil:'domcontentloaded'});
     await one('.paper').waitFor();assert.equal(query('q'),doi);assert.equal(query('paper'),null);
     assert.equal(await page.locator('dialog[open]').count(),0);
     await page.goBack({waitUntil:'domcontentloaded'});await one('.serial-audit').waitFor();
     assert.equal(query('tab'),'about');
     await goto('?tab=about#checks','.serial-audit');
   }
   if(catalog.meta.historyCheck){
     await click('.historic-inventory summary');
     const audit=catalog.meta.historyCheck;
     const early=catalog.events.filter(e=>e.u.slice(0,4)>='2000'&&e.u.slice(0,4)<'2010');
     assert((await one('.historic-inventory summary').innerText()).replaceAll(',','').includes(String(early.length)));
     const controls={...audit.usgsM65,...audit.controlM65};
     const years=await page.locator('.checked-years a').evaluateAll(rows=>rows.map(a=>[a.href,a.querySelector('b').textContent,a.lastElementChild.textContent]));
     assert.equal(years.length,Object.keys(controls).length);
     for(const [href,total,official] of years){
       const params=new URL(href).searchParams,y=params.get('year');
       assert.equal(params.get('scope'),'all');assert.equal(params.get('min'),'6.5');
       assert.equal(+official,controls[y]);
       assert.equal(+total,catalog.events.filter(e=>(e.d.startsWith(y)||e.u.startsWith(y))&&Math.max(...e.alt)>=6.5).length);
     }
     await click('.checked-years a[href*="year=2004"]');
     await one('.event-row').waitFor();
     assert.equal(await one('#year').inputValue(),'2004');
     assert.equal(await page.locator('#year option[value="2000"]').count(),1);
     assert.equal(+await get('.catalog-top .count'),+years.find(([u])=>u.includes('year=2004'))[1]);
     await goto('e/4206/','.paper');
     assert.match(await get('h1'),/汶川/);
     assert.equal(await page.locator('#year option[value="2000"]').count(),1);
     await goto('?tab=about#checks','.serial-audit');
     console.log('Passed annual USGS checks, all-event filtering, year selection and Wenchuan link');
   }
   await click('.serial-audit a[aria-label^="PNAS"][href*="evidence=linked"]');
   await one('.scope-strip').waitFor();
   assert.equal(query('evidence'),'linked');
   assert.equal(await count(),catalog.meta.priority.pnas.linked);
   console.log('Passed PNAS subject/event navigation and RSS checks');
   await goto('e/3145/','.paper');
   await click('.ev-lead [data-act=follow]');
   await click('.pick-journal');await page.fill('#journal-q','GRL');await click('#journal-list [data-pick]');
   const total=await count();
   assert(total>0&&total<expectedGRL);
   const ris=await download('[data-act=risall]');
   const titles=ris.split(/\r?\n/).filter(line=>line.startsWith('T2  - '));
   assert.equal(titles.length,total);
   assert(titles.every(t=>t==='T2  - '+GRL));
   const doi=await one('.paper h3 a').getAttribute('data-key');
   await click('.paper .save');
   await goto('?tab=shelf','.event-row');
   const saved=JSON.parse(await download('[data-act=export]'));
   assert.deepEqual(saved.stars,[3145]);assert.deepEqual(saved.articles,[doi]);
   await click('[data-act=mode][data-value=saved]');
   await one('.paper').waitFor();assert.equal(await count(),1);
   await checkAll('.paper .venue',v=>v===GRL);
   await click('.paper .save');
   await page.locator('#import').setInputFiles({name:'qa.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(saved))});
   await one('.paper').waitFor();
   assert.equal(await count(),1);
   console.log('Passed event-scoped filtering, RIS export and private bookmarks');
   await page.setViewportSize({width:375,height:812});
   await goto('e/2609/?shared=2612&kind=research&method=geodesy#catalog','.paper');
   await click('.pick-journal');await click('[data-pick="0"]');
   assert.equal(query('shared'),'2612');assert.equal(query('method'),'geodesy');assert(query('journal'));
   assert(await count()>0);
   await click('[data-act=clear-journal]');
   await click('.paper .tag');
   assert.equal(query('journal'),null);
   await goto('?tab=library&q='+encodeURIComponent('2025年勘察加海啸SWOT'),'.paper');
   const swot=await count();
   assert.ok(swot>0);
   assert.equal(await page.locator('.query-parts button').count(),4);
   assert.equal(Number(await get('#side [data-value=""] small')),swot);
   assert.equal(await page.evaluate(()=>performance.getEntriesByType('resource').some(r=>r.name.includes('/search/'))),false);
   await page.locator('[data-act="remove-word"]').last().click();
   await page.waitForFunction(n=>Number(document.querySelector('.paper-tools strong')?.textContent.match(/\d+/)?.[0])>n,swot);
   await goto('?tab=library&q='+encodeURIComponent('DOI： https://doi.org/'+doi+'?view=citation'),'.paper');
   assert.equal(await count(),1);
   assert.equal(await one('.paper h3 a').getAttribute('data-key'),doi);
   assert.equal(await page.evaluate(()=>performance.getEntriesByType('resource').filter(r=>r.name.includes('/search/')).length),1);
   await page.evaluate(()=>performance.clearResourceTimings());
   await page.fill('#q','GJI');await page.keyboard.press('Enter');
   await page.waitForFunction(()=>document.querySelector('.paper .venue')?.innerText.includes('Geophysical Journal International'));
   await checkAll('.paper .venue',v=>v.includes('Geophysical Journal International'));
   const gjiTotal=await count();
   assert.ok(gjiTotal>0);
   assert.ok(await page.evaluate(()=>performance.getEntriesByType('resource').some(r=>r.name.includes('/by-journal/'))));
   assert.equal(await page.evaluate(()=>performance.getEntriesByType('resource').some(r=>r.name.includes('/search/'))),false);
   await page.route('**/by-journal/*.json',r=>r.fulfill({status:200,json:[]}));
   await goto('?tab=library&q=GJI','.paper');
   assert.equal(await count(),gjiTotal);
   assert.ok(await page.evaluate(()=>performance.getEntriesByType('resource').some(r=>r.name.includes('/search/'))));
   await page.unroute('**/by-journal/*.json');
   await page.fill('#q','中国地震');await page.keyboard.press('Enter');
   await one('.query-parts a').waitFor();await checkAll('.paper .venue',v=>v.includes('中国地震'));
   await page.fill('#q','Science');await page.keyboard.press('Enter');
   await click('[data-act=only-title]');await checkAll('.paper .venue',v=>v==='Science');
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
   // A paper may use a different reported magnitude from the event catalogue.
   const eventRows=await (await context.request.get(new URL('e/2609/papers.json',base).href)).json();
   const exactTitle=eventRows.find(p=>p.id==='10.1007/s12665-024-11921-7');
   const titleURL=s=>'?tab=library&q='+encodeURIComponent(s);
   assert.ok(exactTitle?.translation);
   for(const text of [exactTitle.title,exactTitle.translation]){
     await goto(titleURL(text),'.paper');
     assert.equal(await count(),1);
     assert.equal(await one('.paper h3 a').getAttribute('data-key'),exactTitle.id);
     assert.match(await get('.query-parts'),/精确匹配/);
     assert.equal(await page.evaluate(()=>performance.getEntriesByType('resource').filter(r=>r.name.includes('/search/')).length),1);
   }
   await page.route('**/by-title/*.json',r=>r.fulfill({status:200,json:{}}));
   await goto(titleURL(exactTitle.title),'.paper');
   assert.equal(await count(),1);
   assert.equal(await one('.paper h3 a').getAttribute('data-key'),exactTitle.id);
   assert.equal(await page.evaluate(()=>performance.getEntriesByType('resource').filter(r=>r.name.includes('/search/')).length),32);
   await page.unroute('**/by-title/*.json');
   await page.fill('#q','10.1144/sp456.1');await page.keyboard.press('Enter');
   await page.waitForFunction(()=>document.querySelector('.paper h3 a')?.dataset.key==='10.1144/sp456.1');
   assert.equal(await count(),1);
   console.log('Passed exact bilingual titles, title routing fallback and short DOI on a fully loaded index');
   await goto('?tab=library&q='+encodeURIComponent('巴青海啸SWOT'),'.matched-events');
   assert.equal(await count(),0);
   assert.match(await get('.empty-cases'),/巴青/);
   assert.ok(await page.locator('.empty-cases a[href*="/e/3387/"]').count());
   await click('[data-act=broaden]');await one('.paper').waitFor();
   assert.equal(query('q'),'巴青');assert.ok(await count()>0);
   console.log('Passed mobile event keywords, exact DOI, journal disambiguation, fallback and narrow-to-full search');
   await goto('weekly/','.week-heading');
   await goto('e/277/#imaging','#imaging');
   assert(await page.locator('#imaging').evaluate(d=>d.open));
   await goto('?tab=about#journal-metrics','#journal-metrics');
   assert.match(await get('#journal-metrics'),/ShowJCR/);
   await click('[data-act=lang]');
   await page.waitForFunction(()=>document.documentElement.lang==='en'&&document.querySelector('#journal-metrics'));
   assert.deepEqual(errors,[]);
   console.log('Passed small screen joint filters, topics, weekly, imaging and language switch');
 }finally{
   if(errors.length)console.error(errors);
   await browser.close();
 }
}
smoke().catch(err=>{console.error(err);process.exitCode=1});
