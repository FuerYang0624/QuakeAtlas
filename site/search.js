/* One query is parsed once per catalogue. Publication and event years stay distinct. */
(function(scope){
'use strict';
const fold=s=>String(s??'').normalize('NFKD').toLowerCase().replace(/ı/g,'i').replace(/[\u0300-\u036f]/g,'').replace(/[\s\-‐‑–—_.，,()（）·:/\\]/g,'').replace(/勘察加/g,'堪察加').replace(/委瑞内拉/g,'委内瑞拉').replace(/正源反演/g,'震源反演');
const plain=s=>String(s??'').normalize('NFKC').trim().replace(/[\u200b-\u200d\ufeff]/g,'');
// Keep bibliographic punctuation and typography out of exact title comparisons.
// Mirrored in tools/build.py. Always check the complete key after shard lookup.
const titleKey=s=>plain(s).normalize('NFKD').toLowerCase().replace(/[^\p{L}\p{N}]/gu,'');
function titleProbe(s){
 const marked=/^(?:title|题名|标题|篇名)\s*[:：]\s*/i;
 const literal=marked.test(s)||/^(?:"[^"]+"|“[^”]+”)$/.test(s);
 const key=titleKey(s.replace(marked,''));
 if(!key)return null;
 // Short event names such as 2025年缅甸地震 can also be translated titles.
 // Leave them as event queries unless the reader explicitly requests a title.
 if(!literal&&key.length<(/[\u3400-\u9fff]/.test(key)?11:15))return null;
 return {key,literal}
}
function doi(s){
 let v=plain(s).replace(/^[<《“"'(]+/,'').replace(/^doi(?:\s*:\s*|\s+)/i,'');
 const citation=/(?:^|[\s,，;；(（])((?:doi\s*:\s*|(?:https?:\/\/)?(?:dx\.)?doi\.org\/)10\.\d{4,9}(?:\/|%2f)\S+)\s*$/i.exec(v);
 if(citation)v=citation[1].replace(/^doi\s*:\s*/i,'');
 const url=/^(?:https?:\/\/)?(?:dx\.)?doi\.org\//i;
 if(url.test(v)){
   v=v.replace(url,'').split(/[?#]/,1)[0];
   try{v=decodeURIComponent(v)}catch{}
 }
 v=v.trim().replace(/[。；;，,.“”"'>》]+$/g,'');
 while(v.endsWith(')')&&v.split(')').length>v.split('(').length)v=v.slice(0,-1);
 return /^10\.\d{4,9}\/\S*$/i.test(v)?v.toLowerCase():'';
}
const aliases=[
 ['source','震源反演','正源反演','震源过程','破裂过程','震源模型','source inversion'],
 ['bp','反投影','反向投影','BP','back projection','backprojection'],
 ['multi','多点源','多子事件','multi-point source','multiple point sources'],
 ['tsunami','海啸','海嘯','津波','tsunami','tsunamis'],
 ['geodesy','大地测量','大地测量学','geodetic','geodesy'],
 ['waveform','地震波形','地震波','波形','waveforms','waveform'],
 ['aftershock','余震','余震序列','aftershock','aftershocks'],
 ['rupture','破裂物理','破裂','断层破裂','fault rupture'],['cycle','震后与应力'],['swot','卫星测高','satellite altimetry'],
 ['tectonics','发震构造'],['ground','强震动'],['synthesis','综述']
];
const methods=[
 ['Finite fault','有限断层','有限断层模型','有限断层反演','有限断层震源反演','finite-fault inversion','finite-fault model'],
 ['Waveform inversion','波形反演','地震波形反演'],['Joint inversion','联合反演'],
 ['Tsunami inversion','海啸反演','海啸波形反演','海啸震源反演'],
 ['Tide gauge','验潮站','潮位站','潮位计'],['HypoDD','双差定位','双差重定位'],
 ['InSAR','合成孔径雷达干涉','干涉雷达'],['Sentinel-1','哨兵一号'],['GNSS','全球导航卫星系统'],
 ['POT','像素偏移追踪','像素偏移跟踪','pixel offset tracking'],['OBP','海底压力计','海底压力'],['OBS','海底地震仪'],['DAS','分布式光纤声学传感']
];
const specific=[
 ['精定位',/精定位|重定位|relocat(?:e|ed|ion)|hypodd|double[- ]difference|precise (?:earthquake|aftershock|hypocent(?:er|ral)) location/i,'地震精定位','震源精定位','重定位','relocation'],
 ['同震形变',/同震(?:形变|变形|位移)|co[- ]?seismic (?:surface |crustal |ground |fault )?(?:deformation|displacement|offset)/i,'同震变形','同震位移','coseismic deformation'],
 ['断层几何',/断[层裂](?:面)?几何|fault (?:plane )?geometr/i,'断裂几何','fault geometry'],
 ['地表破裂',/地表(?:断层)?(?:破裂|断裂)|surface[- ](?:fault[- ]?)?(?:ruptur|break|faulting)|surface[- ]breaking/i,'地表破裂带','surface rupture','surface faulting'],
 ['震源机制',/震源(?:机制|机理)|focal mechanisms?|fault[- ]plane solutions?|moment tensors?|矩张量/i,'震源机制解','focal mechanism','focal mechanisms'],
 ['震后形变',/震后(?:形变|变形|位移)|post[- ]?seismic (?:surface |crustal |ground |fault )?(?:deformation|displacement|offset|motion)/i,'震后变形','震后位移','postseismic deformation'],
 ['滑动分布',/滑[动移](?:量|的)?分布|slip (?:distribution|pattern|model|inversion|heterogeneity)|distribution of (?:coseismic )?slip/i,'滑移分布','slip distribution'],
 ['破裂速度',/破裂速[率度]|rupture (?:speed|velocit)|super[- ]?shear|超剪切/i,'破裂速率','rupture velocity','rupture speed']
];
const kinds=[
 ['preprint','预印本','预印版','preprint','preprints'],
 ['article','期刊论文','期刊文章','journal article','journal articles'],
 ['data','数据集','dataset','datasets'],
 ['conference','会议资料','会议摘要','会议论文','conference abstracts'],
 ['report','研究简报','技术报告','technical report']
];
const splitHan=/[\u3400-\u9fff]/;
const usgs=/^(?:https?:\/\/)?earthquake\.usgs\.gov\/earthquakes\/eventpage\/([A-Za-z0-9_-]+)(?:[/?#]\S*)?$/i;
const D=typeof module!=='undefined'&&module.exports?require('./discovery.js'):scope.QuakeDiscovery;
// Journal membership uses the same canonical keys as the picker. A title hit
// never makes proceedings or a preprint a member of a journal.
function journalIndex(metrics){
 const names=new Map(),short=new Map(),serials=new Map();
 const broad=new Set(['地震','地质','中国地质','海啸','earthquake','earthquakes','science','nature','geology','geophysics','water','remote sensing','seismology','tectonics','earth','sensors','data','land','hazards','tsunami','earthquake engineering']);
 let count=-1;
 for(const [name,abbr] of D.acronyms){
   short.set(D.key(abbr),name);
   short.set(D.key(abbr.replace(/^[\u3400-\u9fff]+\s+/,'')),name)
 }
 function add(list){
   for(const name of list)names.set(D.titleKey(name),name)
 }
 // Common catalogue names also work offline, when optional citation metrics
 // are unavailable or only the first few event records are loaded.
 add([...D.acronyms.keys(),'中国地震','地震','地震地质','地震学报','地球物理学报','Earthquake Science','Science','Nature','Science Advances','Nature Communications','PNAS Nexus','Proceedings of the National Academy of Sciences']);
 function match(word){
   if(count!==metrics.size){
    count=metrics.size;
    for(const [k,v] of metrics){
     if(!names.has(k))names.set(k,k);
     for(const issn of v.issn||[]){
      const n=fold(issn);
      if(!serials.has(n))serials.set(n,new Set());
      serials.get(n).add(k)
     }
    }
   }
   const quoted=/^《[^》]+》$/.test(word);
   const title=word.replace(/^《(.+)》$/,'$1').replace(/^(?:(?:e|p|print|online)[ \-‐‑–]*)?issn(?:-?l|[ -]?(?:print|online))?[\s:]*(?=\d{4}-?\d{3}[\dx]$)/i,''),key=D.titleKey(title),abbr=short.get(D.key(title));
   if(abbr)return {ids:new Set([abbr]),title:names.get(abbr)||abbr};
   if(/^\d{4}-?\d{3}[\dx]$/i.test(title))return {ids:serials.get(fold(title))||new Set(),issn:fold(title),title};
   if(names.has(key))return {ids:new Set([key]),title:names.get(key),optional:!quoted&&broad.has(key)};
   return null
 }
 return {add,match}
}
function create(events,meta,journalFields=()=>[],metrics=new Map()){
 const directory=journalIndex(metrics);
 function isJournal(p,filter){
   if(p.kind!=='article')return false;
   return filter.ids.has(D.journalKey(p))||!!(filter.issn&&!filter.ids.size&&journalFields(p).some(s=>s&&fold(s)===filter.issn))
 }
 const topics=new Map(),terms=new Map(),special=new Map(),ids=new Map(),names=new Map(),hay=new WeakMap();
 for(const [k,...labels] of [...(meta.topics||[]),...aliases])for(const label of [k,...labels])topics.set(fold(label),k);
 for(const label of [...(meta.terms||[]),'SWOT','DART','GPS','GNSS','InSAR'])terms.set(fold(label),label);
 for(const [method,...labels] of methods)for(const label of [method,...labels])terms.set(fold(label),method);
 for(const [label,re,...more] of specific)for(const s of [label,...more])special.set(fold(s),re);
 const types=new Map();
 for(const [kind,...labels] of kinds)for(const name of labels)types.set(fold(name),kind);
 const suffix=[...new Set([...topics.keys(),...terms.keys(),...special.keys(),...types.keys(),'双震'])].filter(w=>splitHan.test(w)).sort((a,b)=>b.length-a.length);
 for(const e of events){
   names.set(e.i,[e.z,e.e,...(e.a||[])].map(fold).join('\0'));
   for(const id of e.ids||[]){
     const k=plain(id).toLowerCase();
     if(!ids.has(k))ids.set(k,new Set());
     ids.get(k).add(e.i)
   }
 }
 function tokenize(raw){
  let s=plain(raw).replace(usgs,'$1')
    .replace(/^(?:https?:\/\/)?(?:www\.)?geonet\.org\.nz\/earthquake\/([0-9p]+)\/?$/i,'$1')
    .replace(/^(?:https?:\/\/)?esm-db\.eu\/(?:fdsnws\/event|esmws\/flatfile)\/1\/query\?eventid=([a-z0-9_-]{5,39})(?:&[^#\s]*)?$/i,'$1')
    .replace(/^esm\s*[:#]?\s+([a-z0-9_-]{5,39})$/i,'$1')
    .replace(/^(?:(?:https?:\/\/)?aria-share\.jpl\.nasa\.gov\/COSEIS-ONE_STOP_SHOP\/[a-z0-9_/-]+\/)?(S[12]-COSEIS_[a-z0-9_-]+)(?:\.(?:png|nc))?$/i,'$1')
    .replace(/^geonet\s*[:#]?\s*(\d{6,9}|20\d\dp\d{6})$/i,'$1')
    .replace(/^(?:https?:\/\/)?geofon\.gfz\.de\/eqinfo\/event\.php\?id=(gfz\d{4}[a-z]{4,7})(?:#\S+)?$/i,'$1')
    .replace(/^(?:https?:\/\/)?geoscope\.ipgp\.fr\/(?:(?:index\.php\/en\/catalog\/earthquake-description|scripts\/seismes\/fiche\.php)\?seis=([a-z0-9_-]{4,28})|seismes\/events\/\d{4}\/([a-z0-9_-]{4,28})\/event\.html)(?:#\S+)?$/i,(_,a,b)=>a||b)
    .replace(/^(?:https?:\/\/)?geoscope\.ipgp\.fr\/seismes\/(?:SEED\/G\/\d{4}\/([a-z0-9_-]{4,28})\.(?:seed\.gz|data\.zip)|events\/\d{4}\/([a-z0-9_-]{4,28})\/[a-z0-9_-][a-z0-9_.-]{0,172}\.(?:html|txt|pdf|jpg))(?:#\S+)?$/i,(_,a,b)=>a||b)
    .replace(/^(?:isc|gcmt|global\s*cmt|gfz|geofon)\s*[:#]?\s*((?:gfz\d{4}[a-z]{4,7}|20\d{10}[a-z]|[01]\d[0-3]\d0[0-5][a-z]|\d{6,12}))$/i,'$1')
    .replace(/^(?:usgs|cenc|emsc)(?:\s*:\s*|\s+(?=(?:[a-z]{2}\w{6,}|[A-Z]{2}\.|\d{8}_\d+)))/i,'')
    .replace(/\b(qa)[ -]+(?=\d)/ig,'$1-').replace(/\b(m[wbs]?)\s+(?=[4-9]\.\d)/ig,'$1')
    .replace(/(20\d{2})\s+年/g,'$1年')
    .replace(/(20\d{2})年(\d{1,2})月(\d{1,2})日?/g,(_,y,m,d)=>[y,m.padStart(2,'0'),d.padStart(2,'0')].join('-'))
     .replace(/(20\d{2}[-/]\d\d[-/]\d\d)/g,' $1 ')
    .replace(/(20\d{2})年/g,' $1 ').replace(/(20\d{2})(?=[\u3400-\u9fff])|(?<=[\u3400-\u9fff])(20\d{2})/g,' $1$2 ')
    .replace(/\b(GNSS|GPS|InSAR|DInSAR|NISAR|SWOT|DART|OBP|OBS|DAS)(?:[-‐‑–—&与和及]+|\s+(?:and|与|和|及)\s+)(?=(?:GNSS|GPS|InSAR|DInSAR|NISAR|SWOT|DART|OBP|OBS|DAS)\b)/ig,'$1 ')
    .replace(/([\u3400-\u9fff])(?=[A-Za-z])|([A-Za-z])(?=[\u3400-\u9fff])/g,'$1$2 ')
    .replace(/(?<=[A-Za-z\u3400-\u9fff])\/(?=[A-Za-z\u3400-\u9fff])/g,' ')
    .replace(/[\s,，、;；+|]+/g,' ').trim();
  const words=s.split(' '),out=[];
  for(let i=0;i<words.length;i++){
   let word=words[i];
   for(let n=Math.min(4,words.length-i);n>=2;n--){
    const part=words.slice(i,i+n).join(' '),key=fold(part);
    const group=directory.match(part);
    if(group&&!group.optional||terms.has(key)||topics.has(key)||special.has(key)||types.has(key)){word=part;i+=n-1;break}
   }
   const pieces=[];
   while(splitHan.test(word)){
    const suffixWord=suffix.find(t=>word.endsWith(t));
    if(!suffixWord||suffixWord.length===word.length)break;
    pieces.unshift(suffixWord);word=word.slice(0,-suffixWord.length).replace(/的$/,'').trim();
   }
   if(word&&!/^(?:地震|震例|主震|earthquakes?)$/i.test(word))out.push(word);
   out.push(...pieces)
  }
  return out.length?out:s?[s]:[]
 }
 function token(word,single){
   const key=fold(word),lower=word.toLowerCase(),label=word;
   const forced=/^(?:qa-?|#)0*\d+$/i.test(word),number=Number(word);
   const year=/^20\d\d$/.test(word)&&number>=2000&&number<=new Date().getFullYear()+1;
   if(forced||(single&&/^\d{1,5}$/.test(word)&&!year)){
     const i=Number(word.match(/\d+/)[0]);return {label,eventIds:new Set([meta.redirects?.[i]||i]),hard:true}
   }
   if(ids.has(lower))return {label,eventIds:ids.get(lower),hard:true};
   if(/^(?:m[wbs]?)?[4-9]\.\d$/i.test(word)){
     const m=word.slice(-3);return {label,eventIds:new Set(events.filter(e=>e.alt.some(x=>Number(x).toFixed(1)===m)).map(e=>e.i)),hard:true}
   }
   if(year||/^20\d\d[-/]\d\d[-/]\d\d$/.test(word)){
     const date=word.replace(/\//g,'-');
     return {label,date,eventIds:new Set(events.filter(e=>e.d.startsWith(date)||e.u.startsWith(date)).map(e=>e.i))}
   }
   if(['ngl','ngloffsets','nglgnss','gnss位移表','同震位移表'].includes(key))return {label,model:true,eventIds:new Set(events.filter(e=>key.endsWith('位移表')?e.offsetTables:e.nglOffsets).map(e=>e.i)),hard:true};
   if(['aria','jplaria','nasajplaria','gsi','日本国土地理院','jpl'].includes(key)){
    const test=e=>key==='gsi'||key==='日本国土地理院'?e.gsi:key==='jpl'?e.aria||e.coseis:e.aria;
    return {label,model:true,eventIds:new Set(events.filter(test).map(e=>e.i)),hard:true};
   }
   if(['coseis','ariacoseis','jplcoseis'].includes(key))return {label,model:true,eventIds:new Set(events.filter(e=>e.coseis).map(e=>e.i)),hard:true};
   if(['s2','sentinel2'].includes(key))return {label,model:true,eventIds:new Set(events.filter(e=>e.s2).map(e=>e.i)),hard:true};
   if(key==='esm')return {label,model:true,eventIds:new Set(events.filter(e=>e.esm).map(e=>e.i)),hard:true};
   if(['nied','geonet'].includes(key))return {label,model:true,eventIds:new Set(events.filter(e=>key==='nied'?e.nied:e.nzSlip).map(e=>e.i)),hard:true};
   if(['usgs','usgs有限断层模型','finitefaultmodel'].includes(key))return {label,model:true,eventIds:new Set(events.filter(e=>e.finite).map(e=>e.i)),hard:true};
   const journal=directory.match(word);
   if(journal&&!journal.optional)return {label,journal,research:true};
   if(types.has(key))return {label,kind:types.get(key),research:true};
   const method=terms.get(key),topic=method?null:topics.get(key),test=special.get(key);
   const methodTopic=method&&({'Back-projection':'bp','Multi-point source':'multi','Tsunami inversion':'tsunami','Waveform inversion':'waveform','Finite fault':'source',SWOT:'swot'})[method];
   if(method||topic||test)return {label,key,method,topic,test,research:true,methodTopic};
   const place=key.replace(/(?:earthquakes?|地震|震例|主震)$/,'');
   const eventIds=new Set();
   if(!place)for(const e of events)eventIds.add(e.i);
   else if(splitHan.test(place)||place.length>=4){
     for(const [i,n] of names)if(n.includes(place))eventIds.add(i)
   }else for(const [i,n] of names)if(n.split('\0').includes(place))eventIds.add(i);
   return {label,key,eventIds,generic:!place,place:!!eventIds.size&&(splitHan.test(place)||place.length>=4)}
 }
 function index(p){
   let field=hay.get(p);
   if(!field){
     const titles=[p.title,p.translation].filter(Boolean).join('\0');
     const text=[titles,p.journal,...journalFields(p),p.authors.join(' '),p.date,...(p.terms||[])].map(fold).join('\0');
     field={titles,text};hay.set(p,field)
   }
   return field
 }
 const titleKeys=new WeakMap();
 function titlesOf(p){
  if(!titleKeys.has(p))titleKeys.set(p,[p.title,p.translation].filter(Boolean).map(titleKey));
  return titleKeys.get(p)
 }
 let previous=null;
 function compile(raw){
   if(previous?.raw===raw&&previous.metrics===metrics.size)return previous;
   const literal=plain(raw),id=doi(literal),journal=!id&&directory.match(literal);
   // A dataset title can end in the DOI of a *different* work.
   const pureID=id&&/^(?:[\s(《“"]*doi\s*[:：]?\s*10\.|(?:https?:\/\/)?(?:dx\.)?doi\.org\/|10\.\d{4,9}\/)/i.test(literal);
   const title=!journal&&!pureID?titleProbe(literal):null;
   const words=id||title?.literal?[]:journal&&!journal.optional?[literal]:tokenize(literal),parts=words.map(w=>token(w,words.length===1));
   const phrase=fold(raw),hasPlace=parts.some(x=>x.place||x.hard);
   const tight=hasPlace&&parts.length<=6&&parts.some(x=>x.research||x.date||x.hard||splitHan.test(x.label));
   const strict=parts.filter(x=>x.hard||(tight&&(x.date||x.place)));
   const rest=parts.filter(x=>!strict.includes(x));
   const research=!!id||!!title?.literal||parts.some(x=>x.research);
   const sameTitle=p=>!!title&&titlesOf(p).includes(title.key);
   const matchesDOI=(p,prefix=false)=>[p.id,...(p.versions||[]).map(v=>v.id||v)].some(v=>prefix?String(v).toLowerCase().startsWith(id):String(v).toLowerCase()===id);
   const selected=new WeakMap();
   // Use a single interpretation for results, type counts and the journal picker.
   // Disambiguate before applying UI filters, even when an exact row is hidden.
   function forRows(rows){
     if(!id&&!title)return {mode:'query',matches:paper};
     if(!selected.has(rows)){
       const exactDOI=p=>matchesDOI(p);
       selected.set(rows,title&&rows.some(sameTitle)?{mode:'title',matches:sameTitle}:
         id&&rows.some(exactDOI)?{mode:'doi',matches:exactDOI}:{mode:'query',matches:paper})
     }
     return selected.get(rows)
   }
   function event(e){
     return !id&&!title?.literal&&parts.every(x=>x.kind?!!e.k?.[x.kind]:x.journal?x.label==='中国地震'&&!!e.cn:x.eventIds?x.eventIds.has(e.i):
       !!(x.method?e.tech?.includes(x.method)||e.finite&&x.method==='Finite fault':e.g[x.topic]))
   }
   function paper(p){
     if(title&&sameTitle(p))return true;
     if(title?.literal)return titlesOf(p).some(s=>s.includes(title.key));
     if(id)return matchesDOI(p,true);
     if(!parts.length)return true;
     if(!strict.length&&/[a-z].*\d/i.test(raw)&&[p.id,...(p.versions||[]).map(v=>v.id||v)].some(v=>v===raw))return true;
     if(strict.length&&!p.events.some(i=>strict.every(x=>x.eventIds.has(i))))return false;
     if(!rest.length)return true;
     const {titles,text}=index(p);
     if(!strict.length&&parts.length>1&&!parts.some(x=>x.journal)&&phrase&&text.includes(phrase))return true;
     return rest.every(x=>{
       if(x.kind)return p.kind===x.kind;
       if(x.journal)return isJournal(p,x.journal);
       if(x.date)return p.date?.startsWith(x.date);
       if(x.method)return (p.terms||[]).includes(x.method)||titles.replace(/[\u3400-\u9fff]/g,' ').toLowerCase().split(/[^a-z0-9-]+/).includes(x.method.toLowerCase())||((x.method==='Back-projection'||x.method==='Multi-point source')&&p.tags.includes(x.methodTopic));
       if(x.test===specific[0][1])return p.terms?.includes('HypoDD')||(x.test.test(titles)&&(/震|quake|foreshock|aftershock|hypocent|epicent|seismi|microseis/i.test(titles)||p.tags.includes('aftershock')));
       if(x.test)return x.test.test(titles);
       if(x.topic)return p.tags.includes(x.topic)||(x.key.length>2&&text.includes(x.key));
       return text.includes(x.key)||(!x.generic&&x.eventIds.size>0&&p.events.some(i=>x.eventIds.has(i)))
     })
   }
   const candidates=strict.length?[...strict[0].eventIds].filter(i=>strict.every(x=>x.eventIds.has(i))):null;
   return previous={raw,id,title,sameTitle,forRows,words,research,event,paper,parts,place:hasPlace,candidates,journal,metrics:metrics.size}
 }
 compile.addTitles=names=>{directory.add(names);previous=null};
 return compile
}
const api={create,doi,fold,titleKey};
if(typeof module!=='undefined'&&module.exports)module.exports=api;
else scope.AtlasSearch=api
})(globalThis);
