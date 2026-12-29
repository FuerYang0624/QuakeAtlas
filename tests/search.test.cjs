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
test('selective file loading is restricted to known event predicates',()=>{
 assert.equal(search('GRL').candidates,null);
 assert.equal(search('SWOT').candidates,null);
 assert.deepEqual(search('2025年堪察加海啸SWOT').candidates,[3145]);
 assert.deepEqual(search('2010年堪察加').candidates,[]);
 assert.deepEqual(search('QA-03145').candidates,[3145]);
});
