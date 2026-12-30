'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {create,doi}=require('../site/search.js');
const meta={topics:require('../config/topics.json').map(t=>t.slice(0,3)),terms:Object.keys(require('../config/terms.json')),redirects:{3433:3145}};
const main={i:3145,z:'俄罗斯堪察加半岛',e:'Kamchatka, Russia',d:'2025-07-30',u:'2025-07-29',alt:[8.8],tech:['SWOT','GNSS'],g:{swot:4,tsunami:12},ids:['us7000abc1','20250729_0000001']};
const old={i:172,z:'智利',e:'Chile',d:'2010-02-27',u:'2010-02-27',alt:[8.8],g:{tsunami:3},ids:['official20100227063411530_30']};
const twin={i:2609,z:'土耳其–叙利亚双震Ⅰ',e:'Türkiye',d:'2023-02-06',u:'2023-02-06',alt:[7.8],g:{bp:2},tech:['Back-projection']};
const baqing={i:3387,z:'西藏巴青',e:'Baqing',d:'2026-01-02',u:'2026-01-01',alt:[6.2],g:{geodesy:2},ids:['NE.20260102014234'],tech:['InSAR']};
const all=[main,old,twin,baqing];
const search=create(all,meta,()=>['GRL','0094-8276']);
const paper={kind:"article",id:'10.1029/2025gl123456',date:'2026-07-01',title:'Observations of a tsunami',translation:'海啸观测',authors:['N. García','F. Yang'],terms:['SWOT'],tags:['tsunami','swot'],journal:'Geophysical Research Letters',events:[3145],versions:[{id:'10.31223/x1(v2)'},'10.5194/egusphere-2025-1']};
test('COSEIS filename, copied URLs, radar and optical searches respect shared products',()=>{
 const name='S1-COSEIS_SAR-A-R-033-tops-20260625_20260618-224236-00069W_00010N-PP-4449-v1_0_0';
 const one={...main,coseis:1,s2:1,ids:[name]},two={...twin,coseis:1,ids:[name]};
 const find=create([one,two,old],meta);
 for(const q of ['COSEIS','JPL',name,name+'.nc','https://aria-share.jpl.nasa.gov/COSEIS-ONE_STOP_SHOP/HISTORIC_EVENTS/2026/m_75_us6000t7zp/'+name+'/'+name+'.png']){
    const s=find(q);assert.ok(s.event(one)&&s.event(two)&&!s.event(old),q)
 }
 for(const q of ['S2','Sentinel-2']){
    const s=find(q);assert.ok(s.event(one)&&!s.event(two)&&!s.event(old),q)
 }
});
test('national fault slip collections, earthquake URLs and NIED file references',()=>{
 const tr={...main,esm:251,ids:['INT-20230206_0000008']};
 const searchESM=create([tr,old],meta);
 for(const q of ['ESM','INT-20230206_0000008','ESM: INT-20230206_0000008','https://esm-db.eu/esmws/flatfile/1/query?eventid=INT-20230206_0000008&include-fields=ESM_event_id,network_code']){
    assert.ok(searchESM(q).event(tr),q);assert.ok(!searchESM(q).event(old),q)
 }
 const nz={...main,nzSlip:1,ids:['2016p858000']};
 const jp={...old,nied:1,ids:['src_nied_160416Kumamoto_v3c.txt']};
 const ids=create([nz,jp],meta);
 for(const q of ['GeoNet','2016p858000','GeoNet: 2016p858000','https://www.geonet.org.nz/earthquake/2016p858000']){
    assert.ok(ids(q).event(nz),q);assert.ok(!ids(q).event(jp),q)
 }
 for(const q of ['NIED','src_nied_160416Kumamoto_v3c.txt']){
    assert.ok(ids(q).event(jp),q);assert.ok(!ids(q).event(nz),q)
 }
});
test('Venezuela aliases resolve to both members of a doublet across views',()=>{
 const twin1={...twin,i:3309,d:'2026-06-25',u:'2026-06-24',z:'委内瑞拉双震Ⅰ',e:'Yumare, Venezuela',a:['委瑞内拉']};
 const twin2={...twin1,i:3310,z:'委内瑞拉双震Ⅱ',e:'Catia La Mar, Venezuela',a:[]};
 const events=[main,twin2,twin1];
 const names=create(events,meta);
 for(const query of ['委内瑞拉','委瑞内拉','委瑞内拉双震','2026年委瑞内拉地震','Venezuela']){
   assert.deepEqual(events.filter(names(query).event).map(e=>e.i),[3310,3309],query);
   assert.equal(names(query).paper({...paper,events:[3310]}),true,query);
 }
 assert(!names('2025年委瑞内拉').event(twin2));
});
test('GEOSCOPE wave packages and station links point back to the event',()=>{
 const lookup=create([{...main,ids:['us6000qw60']},{...old,ids:['japa11070']}],meta);
 for(const [url,event] of [['SEED/G/2025/us6000qw60.data.zip',main],['SEED/G/2011/japa11070.seed.gz',old],
    ['events/2025/us6000qw60/seed-content.txt',main],['events/2011/japa11070/japa11070.pdf',old]]){
  assert.ok(lookup('https://geoscope.ipgp.fr/seismes/'+url).event(event),url)
 }
});
test('Chinese combinations, full-width delimiters, aliases and explicit techniques',()=>{
 for(const q of ['勘察加海啸SWOT','2025年堪察加地震 海啸ＳＷＯＴ','堪察加、海啸，SWOT','Kamchatka tsunami SWOT','2025 年堪察加海啸/SWOT','2025年7月30日勘察加','2025-07-29 Kamchatka','Mw 8.8 堪察加','堪察加2025海啸']) {
  assert.ok(search(q).paper(paper),q);assert.ok(search(q).event(main),q)
 }
 assert.ok(!search('SWOT').paper({...paper,terms:[]}));
 assert.ok(!search('GNSS').paper(paper));
 assert.ok(!search('InSAR').paper({...paper,terms:['NISAR']}));
 assert.ok(search('巴青地震InSAR').paper({...paper,events:[3387],terms:['InSAR']}));
 assert.ok(search('土耳其双震反投影').paper({...paper,events:[2609],tags:['bp']}));
 assert.ok(search('正源反演').paper({...paper,tags:['source']}));
 assert.ok(search('多点源').paper({...paper,tags:['multi']}));
 assert.ok(search('有限断层反演').paper({...paper,terms:['Finite fault']}));
 assert.ok(search('余震精定位').paper({...paper,terms:['HypoDD'],tags:['aftershock']}));
 assert.ok(!search('精定位').paper({...paper,title:'Relocation after a landslide',translation:''}));
});
test('the event date and place must describe the same earthquake',()=>{
 const paired={...paper,events:[3145,172]};
 assert.ok(!search('2010年堪察加地震').paper(paired));
 assert.ok(!search('2026年堪察加').paper(paired));
 assert.ok(search('2025年勘察加').paper(paired));
 assert.ok(search('2026').paper(paired));
 assert.ok(!search('2025').paper(paired));
 assert.ok(!search('QA-03145').paper({...paper,events:[172],title:'QA-03145'}));
});
test('QuakeAtlas redirects, source identifiers and public event URLs',()=>{
 for(const q of ['QA-03145','#3145','QA 03433','us7000abc1','USGS: us7000abc1','20250729_0000001','https://earthquake.usgs.gov/earthquakes/eventpage/us7000abc1/executive?ref=view']){
  assert.deepEqual(all.filter(search(q).event),[main],q);
  assert.ok(search(q).paper(paper),q)
 }
 assert.ok(search('NE.20260102014234').event(baqing));
 assert.ok(search('CENC NE.20260102014234').event(baqing));
 assert.ok(!search('https://other.example/earthquakes/eventpage/us7000abc1/').event(main));
});
test('DOI handles preserved version punctuation and attribution URLs',()=>{
 for(const q of ['DOI：10.1029/2025GL123456。','doi: https://doi.org/10.1029%2F2025GL123456?via=news#main','https://dx.doi.org/10.1029/2025GL123456).','10.1029/2025','doi.org/10.31223/x1(v2)','10.5194/egusphere-2025-1']){
  assert.ok(search(q).paper(paper),q);assert.ok(!search(q).event(main),q)
 }
 assert.equal(doi('10.31223/x1(v2).'),'10.31223/x1(v2)');
 assert.equal(doi('10.1002/(SICI)1099-1234(1999)3:3<100::AID-XYZ>3.0.CO;2-A'),'10.1002/(sici)1099-1234(1999)3:3<100::aid-xyz>3.0.co;2-a');
 assert.equal(doi('https://example.org/10.1029/abc'),'');
 assert.ok(!search('10.1029/2025GL123456X').paper(paper));
});
test('author names, combinations, acronyms, journal titles and ISSN still work',()=>{
 for(const q of ['García','Garcia Yang','Geophysical Research Letters','GRL','0094-8276','堪察加 GRL','Observations of a tsunami']){
  assert.ok(search(q).paper(paper),q)
 }
 assert.ok(!search('sky').paper({...paper,journal:'Sk',authors:['Y. Brown']}));
});
test('catalogue journals, acronyms, ISSNs and everyday words have distinct meanings',()=>{
 const gji={...paper,journal:'Geophysical Journal International'};
 const misleading={...paper,title:'Evaluation of GJI results in Science Advances'};
 const data=new Map([['geophysical journal international',{issn:['0956-540X']}],['science advances',{}]]);
 const q=create(all,meta,()=>[],data);
 for(const name of ['GJI','0956-540X','0956540x','eISSN: 0956-540X','E-ISSN 0956-540X','P-ISSN:0956-540X','e‑ISSN 0956-540X','ISSN：0956-540X','Geophysical Journal International','2025 堪察加 GJI']){
   assert.ok(q(name).paper(gji),name);assert.ok(!q(name).paper(misleading),name);
   assert.ok(!q(name).paper({...gji,kind:'conference'}),name)
 }
 assert.ok(!q('Science Advances').paper(misleading));
 assert.ok(q('Science').journal.optional&&q('Science').paper(misleading));
 assert.ok(!q('《Science》').paper(misleading));
 assert.ok(q('中国地震').paper({...paper,journal:'中国地震'}));
 assert.ok(q('中国地震').event({...baqing,cn:true}));
 assert.ok(!q('中国地震').paper({...paper,events:[3387]}));
 assert.ok(q('Earthquake Science').paper({...paper,journal:'Earthquake Science'}));
 assert.ok(!q('Earthquake Science').paper(misleading));
 q.addTitles(['Geodynamics & Tsunamis']);
 assert.ok(q('Geodynamics and Tsunamis').paper({...gji,journal:'Geodynamics & Tsunamis'}));
});
test('PNAS aliases and both serial numbers exclude Nexus and papers that only cite PNAS',()=>{
 const journal='Proceedings of the National Academy of Sciences';
 const p={...paper,journal};
 const metaByJournal=new Map([[journal.toLowerCase(),{issn:['0027-8424','1091-6490']}]]);
 const find=create(all,meta,()=>[],metaByJournal);
 for(const key of ['PNAS','P.N.A.S.','美国科学院院刊','美国国家科学院院刊','Proc. Natl. Acad. Sci. U.S.A.',journal,
     journal+' of the United States of America','ISSN 0027-8424','E-ISSN 1091-6490','PNAS 勘察加']){
    const m=find(key);
    assert.ok(m.paper(p),key);
    assert.ok(!m.paper({...p,kind:'conference'}),key);
    assert.ok(!m.paper({...p,title:'PNAS',journal:'PNAS Nexus'}),key);
 }
 assert.ok(find('PNAS Nexus').paper({...p,journal:'PNAS Nexus'}));
 assert.ok(!find('PNAS Nexus').paper(p));
 assert.ok(!find('GRL').paper(p));
 assert.ok(find('EPSL').paper({...p,journal:'Earth and Planetary Science Letters'}));
});
test('selective file loading is restricted to known event predicates',()=>{
 assert.equal(search('GRL').candidates,null);
 assert.equal(search('SWOT').candidates,null);
 assert.deepEqual(search('2025年堪察加海啸SWOT').candidates,[3145]);
 assert.deepEqual(search('2010年堪察加').candidates,[]);
 assert.deepEqual(search('QA-03145').candidates,[3145]);
});

test('full titles with magnitude, date and journal words win over inferred event filters',()=>{
 const a={...paper,title:'Rupture process of the Mw7.6 earthquake in Türkiye (2023) from Science Advances',translation:'2023 年土耳其 Mw 7.6 地震的破裂过程',events:[2609]};
 const b={...a,id:'10.1029/other',title:'Rupture process of the Mw7.6 earthquake in Türkiye (2023) from Science Advances revisited',translation:''};
 for(const q of [a.title,a.translation,'“'+a.title+'”','题名：'+a.translation,'Title: '+a.title.toUpperCase().replace('Mw7.6','Mw 7.6')]){
   const plan=search(q),rows=[a,b];
   assert.ok(plan.paper(a),q); assert.equal(plan.forRows(rows).mode,'title',q);
   assert.deepEqual(rows.filter(plan.forRows(rows).matches),[a]);
 }
 assert.ok(search('题名：土耳其').paper(a));
 assert.ok(!search('题名：土耳其').paper({...paper,events:[2609]}));
 assert.equal(search('2025年堪察加地震').title,null);
 assert.ok(!search('Mw7.6 土耳其').paper(a));
});
test('a dataset title beats an embedded reference to another paper',()=>{
 const title='The results and datasets of the 2024 Mw 7.5 Noto earthquake (DOI: '+paper.id+')';
 const data={...paper,title,id:'10.5281/zenodo.1234',kind:'data'};
 const plan=search(title),rows=[data,paper];
 assert.equal(plan.forRows(rows).mode,'title');
 assert.deepEqual(rows.filter(plan.forRows(rows).matches),[data]);
 assert.equal(search('Tsunamis of the Past').forRows([{...paper,title:'Tsunamis of the Past'}]).mode,'title');
 assert.equal(search('DOI: '+paper.id).title,null);
});
test('a short DOI does not select other identifiers starting with it when already loaded',()=>{
 const other={...paper,id:'10.1029/2025gl1234567',versions:['10.5194/egusphere-2025-11']};
 const rows=[paper,other];
 for(const q of ['10.1029/2025gl123456','DOI: 10.5194/egusphere-2025-1','Study, 2025. https://doi.org/10.1029/2025GL123456.','研究题名，doi：10.5194/egusphere-2025-1。']){
  const plan=search(q);
  assert.equal(plan.forRows(rows).mode,'doi',q);
  assert.deepEqual(rows.filter(plan.forRows(rows).matches),[paper]);
 }
 assert.deepEqual(rows.filter(search('10.1029/2025').forRows(rows).matches),rows);
});
test('event names combine with record types, research terms and instrument pairs',()=>{
 const a={...paper,title:'Focal mechanism solutions, surface rupture and postseismic deformation',kind:'preprint',events:[3387],terms:['InSAR','GNSS']};
 for(const q of ['巴青地震震源机制','巴青地震的地表破裂','巴青震后形变','巴青地震预印本','巴青预印版','Baqing preprints','巴青 GNSS-InSAR','巴青GNSS与InSAR','巴青 GNSS and InSAR']){
   assert.ok(search(q).paper(a),q);assert.ok(!search(q).paper(paper),q);
 }
 assert.ok(search('巴青预印本').event({...baqing,k:{preprint:1}}));
 assert.ok(!search('巴青预印本').event({...baqing,k:{article:3}}));
 assert.ok(!search('巴青GNSS和InSAR').paper({...a,terms:['InSAR']}));
 assert.ok(!search('巴青期刊论文').paper(a));
 assert.ok(!search('震源机制').paper({...paper,title:'Mechanism of bridge damage'}));
});
