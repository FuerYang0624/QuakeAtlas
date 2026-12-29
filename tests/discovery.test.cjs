'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const D=require('../site/discovery.js');
const publication=(id,journal,date='2025-06-10',kind='article')=>({id,journal,date,kind});
const metricData=new Map([
 ['blue',{cas:2,if:'10.0',jcr:{Oceans:3,Earth:1}}],
 ['amber',{cas:1,if:'9.9',jcr:{Earth:2}}],
 ['lilac',{cas:1,if:'<0.1',jcr:{Math:4}}],
 ['ash',{if:'10'}]
]);
const papers=[
 publication('d','Unknown','2026-02-01'),publication('a','Amber','2024-02-03'),
 publication('b1','Blue','2023-03-03'),publication('b2','BLUE','2025-03-02'),
 publication('c','Lilac','2024-01-01'),publication('n','Ash','2025-01-01'),
 publication('p','Blue','2026-11-01','preprint')
];
const earthquake=(i,u,m,sig=700,n=0)=>({i,u,m,sig,k:{article:n,report:20}});
test('large events run on the catalogue date and exclude stale, future and sub-threshold events',()=>{
 const items=[earthquake(1,'2026-05-01',6.5),earthquake(2,'2026-04-30',7),
              earthquake(3,'2026-04-30',6.4,2000),earthquake(4,'2026-01-01',9.1,2000),
              earthquake(5,'2026-05-02',8),earthquake(6,'2026-01-02',7)];
 const stamp='2026-05-01T22:12:20Z';
 assert.deepEqual(D.significant(items,stamp).map(e=>e.i),[1,2,6]);
 assert.deepEqual(D.significant(items,stamp,7).map(e=>e.i),[2,6]);
 assert.deepEqual(D.significant(items,stamp,9),[]);
 assert.deepEqual(D.significant([],stamp),[]);
 assert.deepEqual(D.significant(items,null),[]);
});
test('preserve newest, favour significance and research, then display catalogue order',()=>{
 const items=[earthquake(1,'2026-05-01',6.5,0),earthquake(2,'2026-04-30',7,800),
              earthquake(3,'2026-04-30',7,800,25),earthquake(4,'2026-04-29',7,1700),
              earthquake(5,'2026-04-26',6.7,0)];
 assert.deepEqual(D.significant(items,'2026-05-01',6.5,3).map(e=>e.i),[1,3,4]);
 assert.deepEqual(D.significant(items,'2026-05-01',6.5,4).map(e=>e.i),[1,2,3,4]);
 assert.deepEqual(D.significant(items,'2026-05-01',6.5,1).map(e=>e.i),[1]);
 assert.deepEqual(items.map(e=>e.i),[1,2,3,4,5]);
});
test('normalise punctuation but keep subtitles and editions distinct',()=>{
 assert.equal(D.key('Earth, Planets & Space'),D.key('EARTH PLANETS and SPACE'));
 assert.equal(D.key('Journal of Geophysical Research: Solid Earth'),'journal of geophysical research solid earth');
 assert.notEqual(D.key('JGR: Solid Earth'),D.key('JGR: Oceans'));
 assert.equal(D.titleKey('地球物理学报'),D.titleKey('Chinese Journal of Geophysics-Chinese Edition'));
 assert.notEqual(D.titleKey('地球物理学报'),D.titleKey('Chinese Journal of Geophysics'));
 assert.equal(D.journalKey(publication('z','Blue',undefined,'data')),'');
 assert.equal(D.titleKey('科学通报'),D.titleKey('科学通报 · Chinese Science Bulletin'));
 assert.equal(D.titleKey('Chinese Science Bulletin-Chinese'),D.titleKey('科学通报'));
 assert.notEqual(D.titleKey('Chinese Science Bulletin (English edition)'),D.titleKey('科学通报'));
 assert.notEqual(D.titleKey('Science Bulletin'),D.titleKey('科学通报'));
});
test('impact numerically descends, handles <0.1, dates break equal metrics, missing last',()=>{
 const order=sort=>D.sortPapers(papers.slice(),sort,metricData).map(p=>p.id);
 assert.deepEqual(order('impact'),['b2','n','b1','a','c','d','p']);
 assert.deepEqual(order('jcr'),['b2','b1','a','c','d','n','p']);
 assert.deepEqual(order('cas'),['a','c','b2','b1','d','n','p']);
 assert.deepEqual(order('volume'),['b2','b1','a','n','c','d','p']);
 assert.deepEqual(order('journal'),['a','n','b2','b1','c','d','p']);
});
test('a combined filter uses best subject quartile and CAS independently',()=>{
 assert.equal(D.accepts(metricData.get('blue'),'2','1'),true);
 assert.equal(D.accepts(metricData.get('blue'),'2','3'),false);
 assert.equal(D.accepts(metricData.get('blue'),'1','1'),false);
 assert.equal(D.accepts(undefined,'',''),true);
 assert.equal(D.accepts(undefined,'1',''),false);
 assert.equal(D.best(undefined),null);
});
test('a title picker built from a frequency table agrees with grouped articles',()=>{
 const titles=[{kind:'article',journal:'Blue',n:2},{kind:'article',journal:'Amber',n:1}];
 const a=D.group(titles,metricData,p=>p.n), b=D.group(papers,metricData);
 assert.deepEqual(a.get('blue'),b.get('blue'));
 assert.equal(b.size,5);
});
