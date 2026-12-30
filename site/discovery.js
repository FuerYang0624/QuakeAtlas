"use strict";
// Pure discovery rules shared by the directory, paper lists and tests.
(() => {
 const day = 86400000;
 function significant(events, stamp, minimum = 6.5, limit = 4) {
   const today = Date.parse(String(stamp).slice(0, 10));
   const candidates = [];
   for (const [index,e] of events.entries()) {
     const age = (today - Date.parse(e.u)) / day;
     if (!(age >= 0 && age < 120 && e.m >= minimum)) continue;
     const significance = Number(e.sig) || e.m * e.m * 100 / 6.5;
     const research = (e.k?.article || 0) + (e.k?.preprint || 0);
     const interest = Math.min(2000, significance) + Math.min(360, 100 * Math.log2(1 + research)) + (e.m >= 7 ? 100 : 0);
     candidates.push({e,index, score: interest * 2 ** (-age / 55)});
   }
   // The newest qualifying event always has a place, even before any paper appears.
   // Stable catalogue order breaks same-day ties (origin timestamps, newest first).
   if (!candidates.length || limit < 1) return [];
   candidates.sort((a, b) => b.e.u.localeCompare(a.e.u));
   const first = candidates.shift();
   const picks = candidates.sort((a, b) => b.score - a.score).slice(0, limit - 1);
   return [first, ...picks].sort((a,b)=>b.e.u.localeCompare(a.e.u)||a.index-b.index).map(x=>x.e);
 }
 // Dates in the library are calendar dates. Count through the last
 // catalogue check in Beijing time, exactly like the paper date filter.
 function checkDay(stamp) {return Math.floor((Date.parse(stamp)+8*3600000)/day)}
 function recentCount(e,stamp,days=90) {
   const end=checkDay(stamp);
   let n=0;
   for(const d of e.pubDays||[]) if(d<=end && d>end-days)n++;
   return n;
 }
 function researchFocus(events, stamp, minimum=6.5, limit=12) {
   const today=checkDay(stamp);
   if(!Number.isFinite(today)||limit<=0)return [];
   const start=new Date(today*day);
   start.setUTCFullYear(start.getUTCFullYear()-2);
   const cases=[];
   for(const e of events){
     const date=Date.parse(e.d);
     if(!(e.m>=minimum && date>=+start && date<=today*day))continue;
     const n=recentCount(e,stamp);
     if(n)cases.push({e,n,month:recentCount(e,stamp,30)});
   }
   cases.sort((a,b)=>b.n-a.n || b.month-a.month || b.e.m-a.e.m ||
     b.e.d.localeCompare(a.e.d) || b.e.i-a.e.i);
   // Do not add up counts across a doublet. The selected member's own
   // date-filtered paper list is always the denominator of the link.
   const series=new Set(),out=[];
   for(const {e} of cases){
     if(e.s&&series.has(e.s))continue;
     if(e.s)series.add(e.s);
     out.push(e);
     if(out.length===limit)break;
   }
   return out;
 }
 // A short-lived USGS bulletin does not create an atlas ID or modify
 // catalogue magnitudes. Only a known USGS event ID links the two.
 function bulletin(data,now=Date.now(),days=1){
   if(![1,7,30].includes(days))throw Error('Unsupported USGS period');
   const stamp=data?.metadata?.generated;
   if(data?.type!=='FeatureCollection'||data.metadata?.status!==200||!Number.isFinite(stamp)||
      stamp>now+300000||!Array.isArray(data.features))throw Error('Invalid USGS bulletin');
   const events=new Map();
   for(const record of data.features){
     const {id,properties:p,geometry:g}=record||{};
     if(!/^[a-z0-9_-]{3,50}$/i.test(id||'')||p?.type!=='earthquake'||g?.type!=='Point'||
        !Array.isArray(g.coordinates)||p.status==='deleted')continue;
     const [lon,lat,depth]=g.coordinates;
     if(![p.time,p.mag,lat,lon].every(Number.isFinite)||p.time>stamp||p.time<=now-days*day||
         p.mag<4.5||p.mag>10||Math.abs(lon)>180||Math.abs(lat)>90)continue;
     if(events.has(id)&&events.get(id).updated>=p.updated)continue;
     const scale=String(p.magType||'M');
     const mt=/^mw/i.test(scale)?'Mw':/^[a-zA-Z]{1,5}$/.test(scale)?scale:'M';
     events.set(id,{id,m:p.mag,mt,time:p.time,updated:p.updated,lat,lon,
       depth:Number.isFinite(depth)?depth:null,reviewed:p.status==='reviewed',
       place:String(p.place||'').slice(0,180)});
   }
   return {stamp,events:[...events.values()].sort((a,b)=>b.time-a.time)};
 }
 // Keep in sync with tools/journal_metrics.py. Do not fuzzy-match or strip subtitles.
 function key(name) {
   return (name || '').normalize('NFKC').toLowerCase().replace(/&/g, ' and ')
     .replace(/[\s\u2010-\u2015.,:;/()_\-]+/gu, ' ').trim();
 }
 const acronyms = new Map(Object.entries({
   'proceedings of the national academy of sciences':'PNAS',
   'nature communications':'Nat Commun', 'science advances':'Sci Adv',
   'geophysical research letters':'GRL', 'geophysical journal international':'GJI',
   'bulletin of the seismological society of america':'BSSA', 'seismological research letters':'SRL',
   'earth and planetary science letters':'EPSL', 'earth planets and space':'EPS',
   'journal of geophysical research solid earth':'JGR Solid Earth', 'journal of geophysical research oceans':'JGR Oceans',
   'journal of geophysical research earth surface':'JGR Earth Surface', 'nature geoscience':'Nat Geosci',
   'earthquake research advances':'ERA', 'the seismic record':'TSR',
   'international journal of disaster risk reduction':'IJDRR', 'natural hazards and earth system sciences':'NHESS',
   'geochemistry geophysics geosystems':'G3', '地球物理学报 · chinese journal of geophysics':'地球物理学报 CJG'
 }));
 const displayNames = new Map([
   ['地球科学','地球科学 · Earth Science-Journal of China University of Geosciences'],
   ['地球物理学报 · chinese journal of geophysics','地球物理学报 · Chinese Journal of Geophysics'],
   ['地震地质','地震地质 · Seismology and Geology'],
   ['地震','地震 · Earthquake'],
   ['地震学报','地震学报 · Acta Seismologica Sinica'],
   ['武汉大学学报 信息科学版','武汉大学学报（信息科学版）']
 ]);
 const cache = new Map();
 // Verified variants of the same title. Do not fold the
 // separate translated journals into the original publications.
 const aliases = new Map([
   ...['pnas','p n a s','proc natl acad sci u s a','proc natl acad sci usa',
       'proceedings of the national academy of sciences of the united states of america',
       '美国科学院院刊','美国国家科学院院刊','美国国家科学院学报','美国科学院学报']
     .map(label=>[label,'proceedings of the national academy of sciences']),
   ['earth science journal of china university of geosciences','地球科学'],
   ['地球科学 · earth science journal of china university of geosciences','地球科学'],
   ['中国科学 地球科学','scientia sinica terrae'],
   ['中国科学 · 地球科学','scientia sinica terrae'],
   ['科学通报','科学通报 · chinese science bulletin'],
   ['chinese science bulletin chinese','科学通报 · chinese science bulletin'],
   ['chinese science bulletin chinese version','科学通报 · chinese science bulletin'],
   ['地球物理学报', '地球物理学报 · chinese journal of geophysics'],
   ['chinese journal of geophysics chinese edition', '地球物理学报 · chinese journal of geophysics'],
   ['地震地质 · seismology and geology','地震地质'],
   ['地震 · earthquake','地震'],
   ['地震学报 · acta seismologica sinica','地震学报'],
   ['武汉大学学报 信息科学版 · wuhan daxue xuebao xinxi kexue ban','武汉大学学报 信息科学版']
 ]);
 function titleKey(name) {
   const id=key(name);
   return aliases.get(id)||id;
 }
 function journalKey(p) {
   if (p.kind !== 'article' || !p.journal) return '';
   if (!cache.has(p.journal)) cache.set(p.journal, titleKey(p.journal));
   return cache.get(p.journal);
 }
 const best = m => m?.jcr ? Math.min(...Object.values(m.jcr)) : null;
 const jif = m => m?.if === '<0.1' ? 0.05 : m?.if == null ? null : Number(m.if);
 const metricOrder = (a,b,direction=1) => a == null || b == null ? Number(a == null)-Number(b == null) : (a-b)*direction;
 const journalSorts = new Set(['journal','volume','impact','jcr','cas']);
 const collator = new Intl.Collator('zh-Hans', {sensitivity:'base', numeric:true});
 function group(rows, data, frequency=null) {
   const groups = new Map();
   for (const p of rows) {
     const id = journalKey(p);
     if (!id) continue;
     if (!groups.has(id)) groups.set(id, {id, name:displayNames.get(id)||p.journal, count:0, metrics:data.get(id)});
     groups.get(id).count+=frequency?frequency(p):1;
   }
   return groups;
 }
 function compare(a,b,sort) {
   if (!a || !b) return Number(!a)-Number(!b);
   if (sort === 'impact') return metricOrder(jif(a.metrics), jif(b.metrics), -1);
   if (sort === 'jcr') return metricOrder(best(a.metrics),best(b.metrics));
   if (sort === 'cas') return metricOrder(a.metrics?.cas,b.metrics?.cas);
   if (sort === 'volume') return b.count-a.count;
   return collator.compare(a.id,b.id);
 }
 function sortPapers(rows, sort, data) {
   const groups = group(rows,data);
   const ids = Array.from(groups.values()).sort((a,b) => compare(a,b,sort) ||
     (sort==='volume' ? compare(a,b,'journal') : 0));
   // Equal indicators sort by publication date across titles. Same-title sorts
   // keep papers together. Unranked records and non-journals remain reachable.
   const rank = new Map();
   let value = 0;
   ids.forEach((item,i) => {
     if (i && (sort === 'volume' || compare(ids[i-1],item,sort))) value++;
     rank.set(item.id,value);
   });
   const pos = p => rank.get(journalKey(p)) ?? ids.length;
   return rows.sort((a,b) => pos(a)-pos(b) || b.date.localeCompare(a.date) || a.id.localeCompare(b.id));
 }
 function accepts(m,cas,jcr) {
   return (!cas || m?.cas === +cas) && (!jcr || best(m) === +jcr);
 }
 const api = {significant,researchFocus,recentCount,bulletin,key,titleKey,journalKey,acronyms,best,jif,journalSorts,group,compare,sortPapers,accepts};
 if (typeof module !== 'undefined' && module.exports) module.exports = api;
 else window.QuakeDiscovery = api;
})();
