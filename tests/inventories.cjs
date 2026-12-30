/* Run against a built preview with QA_URL, after installing Playwright. */
'use strict';
const {chromium,webkit}=require('playwright');
const assert=require('node:assert/strict');
const base=process.env.QA_URL||'http://127.0.0.1:8000/';
(async()=>{
 const engine=process.env.QA_ENGINE||'chrome',browser=engine==='webkit'?await webkit.launch():await chromium.launch({channel:engine});
 try{
  for(const view of [{width:1280,height:810},{width:390,height:844},{width:320,height:640}]){
   const p=await browser.newPage({locale:'zh-CN',viewport:view});
   const errors=[],fetched=[];
   p.on('pageerror',x=>errors.push(x.message));
   p.on('request',r=>{if(r.url().includes('/observations/'))fetched.push(r.url())});
   const go=async(id,kind)=>{
    const n=fetched.length;
    await p.goto(base+'e/'+id+'/#observations');
    const b=p.locator('[data-act=inventory][data-value='+kind+']');
    await b.waitFor().catch(async error=>{
     console.error('Missing inventory',id,view.width,p.url(),errors,(await p.locator('body').innerText()).slice(0,255));
     throw error
    });
    const geoscope=p.locator('#observations a[href*="geoscope.ipgp.fr/index.php/"]');
    if(id===3145||id===2609){
     const key=id===3145?'us6000qw60':'us6000jllz';
     assert.equal(await p.locator('#observations a[href*="comet.nerc.ac.uk/"]').getAttribute('href'),'https://comet.nerc.ac.uk/earthquakes/'+key+'.html');
     const ff=p.locator('.model-files:not(.geoscope-files):not(.national-model)');
     await ff.locator('summary').click();
     assert.ok((await ff.locator('.rate-plot').count())>=1);
     assert.match(await ff.locator('a[href$=".fsp"]').first().getAttribute('href'),/^https:\/\/earthquake\.usgs\.gov\/(?:product\/finite-fault|pdl\/products)\//);
     assert.ok(await ff.evaluate(n=>n.scrollWidth<=n.clientWidth+1));
     assert.ok((await ff.locator('a[href$=".disp"]').first().innerText()).includes('预测'));
     await ff.locator('summary').click();
     const ip=p.locator('.geoscope-files');
     await ip.locator('summary').click();
     const wave=ip.locator('a[href*="/seismes/SEED/G/"]');
     assert.ok((await wave.getAttribute('href')).includes('/'+key+'.'));
     assert.ok(await wave.isVisible());
     assert.equal(await ip.locator('a[href$="/graphLHZ.pdf"]').count(),1);
     assert.equal(await ip.locator('a[href*="fitP_or_PP"]').count(),1);
     assert.ok(await ip.evaluate(n=>n.scrollWidth<=n.clientWidth+1));
     await ip.locator('summary').click();
     assert.equal(await geoscope.getAttribute('href'),'https://geoscope.ipgp.fr/index.php/en/catalog/earthquake-description?seis='+key)
    }
    assert.equal(fetched.length,n);
    await b.click();
    await p.locator('dialog .inv-entry').first().waitFor();
    assert.equal(fetched.length,n+1);
    const ok=await p.locator('dialog').evaluate(d=>Math.abs(d.getBoundingClientRect().x*2+d.offsetWidth-innerWidth)<2&&d.scrollWidth<=d.clientWidth+1);
    assert.ok(ok,'Off-centre or overflowing inventory '+view.width);
   };
   await go(3145,'water');
   const dialog=p.locator('#modal');
   await dialog.locator('[data-f=method]').selectOption('3');
   const n=Number((await dialog.locator('.inv-total b').innerText()).replace(/\D/g,''));
   assert.ok(n>=10);
   const href=await dialog.locator('.inv-kind a').first().getAttribute('href');
   assert.match(href,/^https:\/\/www\.ngdc\.noaa\.gov\/hazel\/hazard-service\/api\/v1\/tsunamis\/runups\/\d+$/);
   if(n>10){
    await dialog.locator('.inv-pages button').last().click();
    assert.notEqual(await dialog.locator('.inv-kind a').first().getAttribute('href'),href)
   }
   const [d]=await Promise.all([p.waitForEvent('download'),dialog.locator('.inv-save').click()]);
   const stream=await d.createReadStream();let csv='';
   for await(const chunk of stream)csv+=chunk.toString();
   assert.equal(csv.trim().split('\n').length,n+1);
   assert.ok(csv.includes('"Deep ocean gauge"'));
   await dialog.locator('input').fill('zzz999');
   assert.ok(await dialog.locator('.inv-save').isDisabled());
   await p.keyboard.press('Escape');
   if(await dialog.isVisible())await p.keyboard.press('Escape');
   await dialog.waitFor({state:'hidden'});
   await go(3145,'series');
   assert.equal(await p.locator('#observations a[href^="https://nctr.pmel.noaa.gov/"]').getAttribute('href'),'https://nctr.pmel.noaa.gov/kamchatka20250729/');
   const files=dialog.locator('.sea-file');
   assert.equal(await files.count(),86);
   await dialog.locator('select').selectOption('2');
   assert.equal(await files.count(),60);
   await dialog.locator('select').selectOption('1');
   await dialog.locator('input').fill('DART 21413');
   assert.equal(await files.count(),1);
   const stationLink=await files.locator('a').getAttribute('href');
   assert.equal(stationLink,'https://www.ngdc.noaa.gov/hazard/data/DART/20250729_kamchatka/dart21413_20250727to20250803_meter.txt');
   const [data]=await Promise.all([p.waitForEvent('download'),dialog.locator('.inv-save').click()]);
   let receipt='';
   for await(const chunk of await data.createReadStream())receipt+=chunk.toString();
   assert.equal(receipt.trim().split('\n').length,2);
   assert.ok(receipt.includes(stationLink)&&receipt.includes('repeated_timestamps'));
   await dialog.locator('.dismiss').click();
   await go(498,'series');
   assert.equal(await files.count(),2);
   assert.ok((await dialog.innerText()).includes('两次地震'));
   await dialog.locator('.dismiss').click();
   await go(2609,'ngl');
   await dialog.locator('[data-f=radius]').selectOption('100');
   await dialog.locator('input').fill('antp');
   const url=await dialog.locator('.inv-series a').first().getAttribute('href');
   assert.equal(url,'https://geodesy.unr.edu/gps_timeseries/IGS20/tenv3/IGS20/ANTP.tenv3');
   await dialog.locator('.dismiss').click();
   await p.goto(base+'?tab=about#coverage');
   const scope=p.locator('#coverage'),find=scope.locator('input'),rows=scope.locator('li');
   await find.waitFor();
   assert.ok(await rows.count()>=140);
   assert.ok(await scope.evaluate(d=>d.scrollWidth<=d.clientWidth+1&&document.documentElement.scrollWidth<=innerWidth+1));
   for(const [q,serial]of [['PNAS','0027-8424'],['E-ISSN 1944-8007','0094-8276'],['EPSL','0012-821X'],['地震学报','0253-3782'],['ISSN 2194-9050','2194-9050']]){
    await find.fill(q);
    assert.equal(await rows.count(),1);
    assert.ok((await rows.innerText()).includes(serial),q+' did not resolve to '+serial)
   }
   await find.fill('');
   await scope.locator('select').selectOption('monitored');
   assert.equal(await rows.count(),90);
   for(const code of ['0094-8276','0012-821X','0027-8424']){
    await find.fill(code);assert.equal(await rows.count(),1);
   }
   await find.fill('');
   await scope.locator('select').selectOption('series');
   assert.ok(await rows.count()>=4);
   for(const [serial,type]of [['2194-9050','conference'],['1682-1777','conference'],['2688-6294','report'],['0096-3941','report']]){
    await find.fill(serial);
    assert.equal(await rows.count(),1);
    const sources=await rows.locator('a[href*="repo="]').evaluateAll(el=>el.map(e=>new URL(e.href).search));
    assert.ok(sources.length>0);
    for(const v of sources)assert.equal(new URLSearchParams(v).get('kind'),type);
   }
   await scope.locator('select').selectOption('');
   await find.fill('2029-6991');
   assert.match(await rows.innerText(),/VILNIUS TECH/);
   await find.fill('PNAS');
   await scope.locator('select').selectOption('empty');
   assert.equal(await rows.count(),0);
   await scope.locator('select').selectOption('');
   const amount=Number((await rows.locator('.coverage-count a').innerText()).replace(/\D/g,''));
   await rows.locator('.coverage-count a').click();
   await p.locator('.paper').first().waitFor();
   assert.equal(new URL(p.url()).searchParams.get('journal'),'Proceedings of the National Academy of Sciences');
   assert.ok(amount>=73);
   assert.equal(Number((await p.locator('#edits .paper-tools>strong').innerText()).replace(/\D/g,'')),amount);
   for(const [serial,type]of [['1682-1777','conference'],['2688-6294','report']]){
    await p.goto(base+'?tab=about#coverage');
    await find.fill(serial);
    const jump=rows.locator('.coverage-count a');
    const total=Number((await jump.innerText()).replace(/\D/g,''));
    await jump.click();
    await p.locator('.paper').first().waitFor();
    assert.equal(new URL(p.url()).searchParams.get('kind'),type);
    assert.equal(Number((await p.locator('#edits .paper-tools>strong').innerText()).replace(/\D/g,'')),total);
   }
   for(const [id,part,site] of [[3145,'us6000qw60_24hr','SKUR'],[3309,'MapOffsets_us6000t7zp','3310'],[2609,'us6000jllz_final5min','MLY1'],[2612,'us6000jlqa_final5min','EKZ1'],[3086,'ResourcePlot_us7000pn9s','']]){
    await p.goto(base+'e/'+id+'/#observations');
    const deck=p.locator('details.ngl-offsets');
    await deck.locator(':scope > summary').click({timeout:11000});
    assert.equal(await deck.locator('a[href^="https://geodesy.unr.edu/news_items/"][href*="'+part+'"]').count(),1);
    if(site)assert.ok((await deck.innerText()).includes(site),site);
    if([3309,3086].includes(id))assert.equal(await deck.locator('a[href$=".txt"]').count(),0);
    assert.ok(await deck.evaluate(el=>el.scrollWidth<=el.clientWidth+1&&document.documentElement.scrollWidth<=innerWidth+1));
   }
   for(const [id,kind,selector]of [[3145,'gsi','.gsi-files'],[3309,'nisar','.response-files'],[1895,'aria','.response-files']]){
    await p.goto(base+'e/'+id+'/#observations');
    const deck=p.locator('#observations '+selector);
    await deck.locator(':scope > summary').click({timeout:11000});
    if(kind==='gsi'){
     assert.equal(await deck.locator('a[href="https://doi.org/10.57499/research_2026_001"]').count(),1);
     assert.equal(await deck.locator('a[href$="/2026-001-C/download-e.html"]').count(),1);
     assert.ok((await deck.innerText()).includes('model.dat'));
    }else{
     const sar=deck.locator('[data-type="sar"]').first();
     await sar.locator('summary').click({timeout:11000});
     if(kind==='nisar'){
      assert.ok(await sar.locator('a[href*="/NISAR/"][href$=".tif"]').count()>=3);
      assert.ok(await deck.locator('a[href*="/e/3310/"][href$="#observations"]').count());
     }else{
      assert.ok(await deck.locator('a[href*="SRL-Data_Mine"]').count());
     }
     assert.equal(await deck.locator('a[href*="-COSEIS_"]').count(),0);
    }
    assert.ok(await deck.evaluate(n=>n.scrollWidth<=n.clientWidth+2));
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   }
   for(const [id,other] of [[3309,3310],[3310,3309],[2609,2612],[2612,2609]]){
    await p.goto(base+'e/'+id+'/#observations');
    const deck=p.locator('#observations .coseis-files');
    await deck.locator('summary').click({timeout:11000});
    assert.ok(await deck.locator('a[href*="/e/'+other+'/"][href$="#observations"]').count());
    assert.equal(await deck.locator('a[href*="/e/'+id+'/"]').count(),0);
    assert.ok(await deck.locator('a[href^="https://aria-share.jpl.nasa.gov/"][href$=".png"]').count());
    assert.equal(await deck.locator('.one-model').count(),await deck.locator('a[href$=".nc"]').count());
    assert.ok((await deck.innerText()).includes('Sentinel-2'));
    assert.ok(await deck.evaluate(n=>n.scrollWidth<=n.clientWidth+1));
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   }
   for (const [id,key] of [[2609,'INT-20230206_0000008'],[2612,'INT-20230206_0000222']]){
    await p.goto(base+'e/'+id+'/#observations');
    const box=p.locator('#observations .esm-stations');
    await box.locator('summary').click({timeout:11000});
    assert.ok((await box.innerText()).includes(key));
    assert.equal(await box.locator('a[href*="eventid='+key+'"]').count(),2);
    assert.ok(await box.evaluate(n=>n.scrollWidth<=n.clientWidth+1));
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   }
   for(const [id,cls,count] of [[1350,'nz-model',2],[751,'nz-model',1],[1248,'nied-model',2],[2767,'nied-model',1]]){
    await p.goto(base+'e/'+id+'/#observations');
    const deck=p.locator('#observations .'+cls);
    await deck.locator('summary').click({timeout:11000});
    assert.equal(await deck.locator('.one-model').count(),count);
    assert.ok(await deck.evaluate(n=>n.scrollWidth<=n.clientWidth+1));
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
    if(id===1350){
     assert.equal(await deck.locator('a[href$=".fsp"]').count(),2);
     assert.equal(await deck.locator('a[href$=".csv"]').count(),2);
     assert.match(await deck.innerText(),/21\.93 m/);
     assert.match(await deck.innerText(),/24\.8 m/);
     assert.equal(await deck.locator('.units-caution').count(),0)
    }
    if(id===751){
     assert.equal(await deck.locator('.units-caution').count(),1);
     assert.doesNotMatch(await deck.innerText(),/0\.97 m/)
    }
    if(id===1248){
     assert.equal(await deck.locator('a[href*="/inversion_rp/"]').count(),1);
     assert.match(await deck.innerText(),/160416Kumamoto_v3c\.txt/);
     assert.match(await deck.innerText(),/160416Kumamoto_v3rp\.txt/);
     assert.equal(await deck.locator('a[href$=".txt"]').count(),0)
    }
    if(id===2767)assert.match(await deck.innerText(),/未列出数字模型/)
   }
   assert.deepEqual(errors,[]);
   console.log('Passed scoped GNSS and tsunami search, lazy files and CSV',engine,view.width);
   await p.close()
  }
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
