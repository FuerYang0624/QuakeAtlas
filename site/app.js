"use strict";
(()=>{
const $=(q,r=document)=>r.querySelector(q), $$=(q,r=document)=>[...r.querySelectorAll(q)];
const root=new URL(document.documentElement.dataset.root||'./',location.href);
const repo='https://github.com/FuerYang0624/QuakeAtlas';
const base=(file='')=>new URL(file,root).href;
// Browsers resolve a relative favicon again after history.pushState().
const icon=$('link[rel=icon]'),mark=icon?.href||base('mark.svg');
if(icon)icon.href=mark;
// In-memory caches belong to one verified catalogue revision. Keep metadata
// checks live. Only hold small route files, not every full-text shard, here.
const localFiles=new Map();
async function fetchJSON(path,force){
 const response=await fetch(base(path),{cache:force?'reload':/^(search|by-journal|by-title)\//.test(path)?'default':'no-cache'});
 if(!response.ok)throw Error('HTTP '+response.status);
 return response.json()
}
function read(path,force=false){
 if(force||/^(meta\.json|catalog\.json|search\/|e\/\d+\/papers\.json)/.test(path))return fetchJSON(path,force);
 let task=localFiles.get(path);
 if(!task){
   task=fetchJSON(path,false).catch(err=>{
     if(localFiles.get(path)===task)localFiles.delete(path);
     throw err
   })
 }
 localFiles.delete(path);
 localFiles.set(path,task);
 if(localFiles.size>22)localFiles.delete(localFiles.keys().next().value);
 return task
}
const esc=(s='')=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const enc=encodeURIComponent,fmt=n=>Number(n||0).toLocaleString('en-US');
const abbr=i=>'QA-'+String(i).padStart(5,'0');
const f1=n=>Number(n).toFixed(1);
const storage={get(k,x){try{return JSON.parse(localStorage.getItem('qa.'+k))??x}catch{return x}},
 set(k,x){try{localStorage.setItem('qa.'+k,JSON.stringify(x));return true}catch{return false}}};
let query=new URLSearchParams(location.search);
let english=(query.get('lang')||storage.get('lang','zh'))==='en';
const t=(cn,en)=>english?en:cn;
const icons={
 compare:'<path d="M12 3v18M3 6h6M1.5 12H9m-4 6h4m6-12h4m-4 6h7.5M15 18h6"/>',
 fault:'<path d="m16 2-7 9h6l-7 11M3 5h6M15 19h6"/>',
 sequence:'<circle cx="9" cy="14" r="6"/><circle cx="17" cy="6" r="3"/><circle cx="19" cy="16" r="2"/>',
 draft:'<path d="M5 3h9v6h5M4 3h10l5 6v3M4 3v18h6m3-3 6-6 2 2-6 6-3 1zM7 12h6M7 16h2"/>',
 journals:'<path d="M4 4h4v16H4zm4 0h4v16H8zm5 1 4-1 4 15-4 1zM4 8h8m-8 9h8"/>',
 graph:'<path d="M3 3v18h18M7 16v-4m6 4V6m6 10V9"/>',
 search:'<circle cx="10.5" cy="10.5" r="7.4"/><path d="m16 16 5 5"/>',
 arrow:'<path d="M4 12h16m-7-7 7 7-7 7"/>',
 back:'<path d="M20 12H4m7-7-7 7 7 7"/>',
 upRight:'<path d="M5 19 19 5M6 5h13v13"/>',
 bookmark:'<path d="M6 3h12a1 1 0 0 1 1 1v17l-7-4-7 4V4a1 1 0 0 1 1-1Z"/>',
 rss:'<circle cx="5" cy="19" r="1.3"/><path d="M4 10a10 10 0 0 1 10 10M4 4a16 16 0 0 1 16 16"/>',
 world:'<circle cx="12" cy="12" r="9.5"/><path d="M3 12h18M12 2.5c5 4.8 5 14.2 0 19-5-4.8-5-14.2 0-19Z"/>',
 layers:'<path d="m2 8 10-5 10 5-10 5L2 8Zm0 4 10 5 10-5M2 16l10 5 10-5"/>',
 zoom:'<path d="M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6"/>',
 close:'<path d="m6 6 12 12M18 6 6 18"/>',
 chevron:'<path d="m7 10 5 5 5-5"/>',
 next:'<path d="m9 6 6 6-6 6"/>',
 prev:'<path d="m15 6-6 6 6 6"/>',
 filter:'<path d="M4 7h8m4 0h4M4 17h3m4 0h9M14 5v4M9 15v4"/>',
 sort:'<path d="M3 6h10M3 11h7M3 16h4m10-12v16m-4-4 4 4 4-4"/>',
 clock:'<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2.5"/>',
 copy:'<rect x="8" y="8" rx="2" width="12" height="13"/><path d="M15 5V3H3v12h2"/>',
 share:'<path d="M12 15V3m0 0L7 8m5-5 5 5M5 11H4v10h16V11h-1"/>',
 down:'<path d="M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5"/>',
 list:'<path d="M8 5h13M8 12h13M8 19h13M3 5h.1M3 12h.1M3 19h.1"/>',
 map:'<path d="M3 5 9 3l6 2 6-2v16l-6 2-6-2-6 2V5Zm6-2v16m6-14v16"/>',
 pinpoint:'<circle cx="12" cy="11" r="3"/><path d="M19 11c0 5-7 11-7 11S5 16 5 11a7 7 0 1 1 14 0Z"/>',
 book:'<path d="M12 6c-3-2-6-3-10-2v15c4-1 7 0 10 2 3-2 6-3 10-2V4c-4-1-7 0-10 2Zm0 0v15"/>',
 check:'<path d="m4 13 5 5L20 6"/>',
 info:'<circle cx="12" cy="12" r="9.5"/><path d="M12 11v6m0-10v.25"/>',
 plus:'<path d="M5 12h14M12 5v14"/>',
 minus:'<path d="M5 12h14"/>',
 waves:'<path d="M2 12h4l2-5 3 13 3-17 3 12 1-3h4"/>',
 calendar:'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M8 3v4m8-4v4M3 10h18"/>',
 tsunami:'<path d="M3 16c2-7 12-13 17-6-3-1-6 3-3 5M2 19q3-3 7 0t7 0q3-2 6 0"/>',
 menu:'<path d="M3 6h18M3 12h18M3 18h18"/>',
 papers:'<path d="M5 3h10l4 4v14H5V3Zm10 0v5h4M8 12h8m-8 4h6"/>',
};
const ic=(name,n=17)=>`<svg class="icon i-${name}" aria-hidden="true" focusable="false" width="${n}" height="${n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8">${icons[name]||''}</svg>`;
const button=(action,icon,label,extra='',content='',cls='square')=>`<button type="button" data-act="${action}" ${extra} class="${cls}" title="${esc(label)}" aria-label="${esc(label)}">${ic(icon)}${content}</button>`;
const linkOut=(url,body,cls='')=>`<a href="${esc(url)}" class="${cls}" rel="noopener noreferrer" target="_blank">${body}</a>`;
const ext=p=>/^https:\/\/[^/\s]+\/[^\s]*$/i.test(p.url||'')?p.url:'https://doi.org/'+enc(p.id).replace(/%2F/gi,'/');
const D=window.QuakeDiscovery;
const journals=window.QuakeJournals({t,ic,esc,fmt,enc,base,linkOut,showDialog,$});
const paths={home:'',library:'?tab=library',shelf:'?tab=shelf',about:'?tab=about'};
// Only the site's own document routes participate. Data files, citation
// downloads, external links and modified clicks keep normal browser behavior.
function route(url){
 if(url.origin!==root.origin||!url.pathname.startsWith(root.pathname))return null;
 const path=url.pathname.slice(root.pathname.length).replace(/index\.html$/,'');
 const event=path.match(/^e\/(\d+)\/$/);
 if(event)return {tab:'event',active:Number(event[1])};
 if(path==='weekly/')return {tab:'weekly',active:0};
 if(path!=='')return null;
 const section=url.searchParams.get('tab');
 return {tab:Object.hasOwn(paths,section)?section:'home',active:0}
}
let {tab,active}=route(new URL(location.href))||{tab:'home',active:0};
const eventURL=(i,key)=>i?base('e/'+i+'/'+(key?'?paper='+enc(key):'')):base('?tab=library'+(key?'&q='+enc(key)+'&paper='+enc(key):''));
const label=e=>english?e.e:e.z;
const enZh=s=>/[\u3400-\u9fff]{3}/.test(s);
const cname=(p)=>p.translation&&enZh(p.translation)?p.translation:p.title;
// A Japanese title can also contain three or more consecutive Han characters.
const jaReading=p=>p.translation&&enZh(p.translation)&&/[\u3040-\u30ff]/.test(p.title);
const pTitle=p=>jaReading(p)?(english?p.title:p.translation):
 p.translation&&(english?enZh(p.title):!enZh(p.title))?p.translation:p.title;
const isMachineNote=p=>/^(?:Qwen|DeepSeek)/.test(p.model||'');
const kind=k=>({article:t('期刊论文','Journal'),preprint:t('预印本','Preprint'),conference:t('会议资料','Conference'),data:t('数据与模型','Data & models'),report:t('研究简报','Report')})[k]||'';
const sourceLabel=b=>({online:t('在线发表','Published online'),published:t('出版日期','Publication'),registered:t('登记日期','Registered'),seen:t('首次发现','First seen'),issued:t('公开日期','Released'),posted:t('预印本上线','Posted'),indexed:t('索引所列日期','Index date')})[b]||'';
const dateTime=time=>time?new Date(time).toISOString().slice(0,16).replace('T',' '):'—';
const beijing=time=>time?dateTime((typeof time==='number'?time:Date.parse(time))+8*3600000):'—';
let extraNames=[],verificationLeads=[],atlas=[],meta={},current=null,evInfo=null,evPapers=[],recentRows=[],topics={},byId=new Map();
let previewRequest,previewData=null;
let allRows=[],paperMap=new Map(),loading=null,ready=false,fetchError=false;
const savedList=k=>{let items=storage.get(k,[]);return new Set(Array.isArray(items)?items:[])};
const saves=savedList('stars'),savedPapers=savedList('articles');
const correctedId=id=>Object.hasOwn(meta.workRedirects||{},id)?meta.workRedirects[id]:id;
const familyIds=p=>p?[p.id,...(p.versions||[]).map(k=>k.id||k)]:[];
function reconcile(rows){
 let changed=false;
 for(const p of rows){
  for(const v of p.versions||[]){
   if(savedPapers.delete(v.id||v)){savedPapers.add(p.id);changed=true}
  }
 }
 if(changed)storage.set('articles',[...savedPapers]);
 return rows
}
let scope,pageNo,search,region,method,year,mag,sort,category,term,mode,linkType,shared,journal,cas,jcr,filtersOpen,repository;
let pickerRows=[],hiddenTopics=false,toastTimeout,activePaper=null,focusBefore=null,smallMapObserver=null;
function restoreQuery(){
 const value=name=>query.get(name)||'';
 scope=value('scope')||(value('q')?'all':'focus');
 if(!['all','focus','ocean','with'].includes(scope))scope='focus';
 if(tab==='shelf')scope='all';
 pageNo=Math.max(1,+value('page')||1);
 if(!Number.isInteger(pageNo))pageNo=1;
 search=value('q');region=value('region');method=value('method');year=value('year');
 mag=value('min');sort=value('sort');category=value('kind');term=value('term');
 mode=['list','updates','saved'].includes(value('mode'))?value('mode'):'list';
 if(['7','30','90'].includes(value('days'))&&tab!=='home')year='last'+value('days');
 linkType=active&&/^(title|named|abstract|sequence|versions|verified|sample)$/.test(value('evidence'))?value('evidence'):'';
 if(tab==='library'&&['subject','linked'].includes(value('evidence')))linkType=value('evidence');
 shared=active&&/^(?:only|any|[1-9]\d{0,8})$/.test(value('shared'))?value('shared'):'';
 const rank=name=>/^[1-4]$/.test(value(name))?value(name):'';
 journal=value('journal').slice(0,500);cas=rank('cas');jcr=rank('jcr');
 if(tab==='home'||(tab==='shelf'&&mode==='list'))journal=cas=jcr='';
 if(journal||cas||jcr){category='article';repository=''}
 repository=archiveCategory(category)?value('repo').slice(0,170):'';
 filtersOpen=!!(term||year||method||(active&&linkType)||shared);
}
restoreQuery();
const star=(id,paper=false)=>{
 const yes=(paper?savedPapers:saves).has(id)||(paper&&familyIds(paperMap.get(id)).some(k=>savedPapers.has(k)));
 const verb=paper?(yes?t('取消收藏','Remove saved paper'):t('收藏文献','Save paper')):(yes?t('取消关注','Unfollow'):t('关注震例','Follow'));
 return button(paper?'save':'follow','bookmark',verb,`data-key="${esc(id)}" aria-pressed="${yes}"`,'','square save');
};
const topicMark={source:'pinpoint',geodesy:'map',tsunami:'tsunami',bp:'waves',rupture:'fault',multi:'layers',waveform:'waves',tectonics:'layers',aftershock:'sequence',cycle:'clock',ground:'waves',swot:'world',landslide:'layers',impact:'graph'};
const chips=(tags,limit=4,links=false)=>tags.slice(0,limit).map(k=>{
 const inner=`${ic(topicMark[k]||"layers",14)}${esc(topics[k])}`,cls='tag tag-'+esc(k);
 return links?`<a class="${cls}" href="${base('?tab=library&method='+enc(k))}">${inner}</a>`:
   `<button type="button" class="${cls}" data-act="method" data-value="${esc(k)}" aria-pressed="${method===k}">${inner}</button>`;
}).join('');
const badge=k=>`<span class="badge b-${k}">${ic(({article:'book',preprint:'draft',data:'layers',conference:'world',report:'papers'})[k]||'papers',13)}${kind(k)}</span>`;
const paperCount=e=>(e.k.article||0)+(e.k.preprint||0);
const pageKey=()=>tab==='event'?current?.i||0:0;
function notify(s){const node=$('#toast');const host=$('#modal').open?$('#modal'):document.body;if(node.parentNode!==host)host.append(node);clearTimeout(toastTimeout);node.textContent=s;node.classList.add('on');toastTimeout=setTimeout(()=>node.classList.remove('on'),3000)}
function setQuery(){
 const u=new URL(location.href);
 for(const [key,v]of Object.entries({q:search,journal,cas,jcr,quick:tab==='home'&&quickMin===7?'7':'',locate:tab==='home'&&selectedId||'',focus:tab==='home'&&quickMode==='recent'?'recent':'',scope:tab==='home'&&scope!=='focus'?scope:'',region,year:year.startsWith('last')?'':year,days:year.startsWith('last')?year.slice(4):'',method,min:mag,kind:category,repo:archiveCategory(category)?repository:'',term,sort,evidence:linkType,shared,mode:mode==='list'?'':mode,page:pageNo>1?pageNo:''})){
    if(v)u.searchParams.set(key,v);else u.searchParams.delete(key);
 }
 history.replaceState(history.state,'',u);
 mainKey=pageKeyOf(u);
}
// A follow is private to the browser. Only changes to research identifiers
// and version membership matter. Corrected metadata and prose alone stay quiet.
const checkedResearch=new Map();
function snapshotOf(e){
 return {v:e.researchKey||'-',a:e.k.article||0,p:e.k.preprint||0};
}
function rememberResearch(){
 const ok=storage.set('checked',Object.fromEntries(checkedResearch));
 if(!ok)notify(t('浏览器未允许保存阅读进度','Review status could not be saved'));
}
function initResearch(){
 const data=storage.get('checked',{});
 let changed=false;
 for(const i of saves){
   const e=byId.get(i);if(!e)continue;
   const old=data?.[i];
   const valid=typeof old?.v==='string'&&/^(?:-|[a-f0-9]{16})$/.test(old.v)&&Number.isInteger(old.a)&&Number.isInteger(old.p);
   checkedResearch.set(i,valid?old:snapshotOf(e));
   if(!valid)changed=true;
 }
 if(changed)rememberResearch();
}
function updatedResearch(e){
 return e&&saves.has(e.i)&&checkedResearch.has(e.i)&&checkedResearch.get(e.i).v!==(e.researchKey||'-');
}
function deltaBar(e){
 if(!updatedResearch(e))return '';
 const a=checkedResearch.get(e.i),b=snapshotOf(e);
 const values=(a.a===b.a&&a.p===b.p)?t('论文总数未变，收录条目或版本有调整。','Counts are unchanged. Works or versions have changed.'):
 t(`期刊论文 ${a.a} → ${b.a} 篇 · 独立预印本 ${a.p} → ${b.p} 篇`,`Articles ${a.a} → ${b.a} · Preprints ${a.p} → ${b.p}`);
 return `<div class="review-bar"><div><strong>${t('关注后文献有变动','Research updates')}</strong><p>${values}</p></div>
 <div><a class="more" href="${esc(eventURL(e.i))}?kind=research&amp;sort=added#catalog">${t('按收录时间查看','Review latest')}</a>
 <button class="line" data-act="reviewed">${ic('check',14)} ${t('标为已看','Mark reviewed')}</button></div></div>`;
}
const authorHome=()=>linkOut('https://fueryang0624.github.io/',t('杨俯尔 · 学术主页','Fuer Yang')+' '+ic('upRight',14),'author-home');
function header(){
 const changed=[...saves].filter(i=>updatedResearch(byId.get(i))).length;
 const compact={home:t('震例','Events'),library:t('文献','Library'),weekly:t('周报','Week'),shelf:t('关注','Saved'),about:t('说明','About')};
 const nav=[['home',t('震例目录','Events')],['library',t('文献检索','Library')],['weekly',t('周报','Weekly')],['shelf',t('我的关注','Saved')],['about',t('收录说明','Sources')]];
 $('#head').innerHTML=`<div class="wrap top-inner">
 <a class="logo" href="${base()}"><img width="36" height="36" alt="" src="${mark}"><span translate="no">QuakeAtlas</span><i></i><strong>${t('震例文库','Research Atlas')}</strong></a>
 <nav aria-label="${t('主导航','Main navigation')}">${nav.map(([k,v])=>`<a href="${base(k==='weekly'?k+'/':paths[k])}" ${(tab===k||(tab==='event'&&k==='home'))?'aria-current="page"':''}><span class="full-nav">${v}</span><span class="small-nav">${compact[k]}</span>${k==='shelf'&&changed?'<sup class="unseen" title="'+t('文献有变动的震例','Events with updates')+'">'+fmt(changed)+'</sup>':k==='shelf'&&(saves.size+savedPapers.size)>0?'<sup>'+fmt(saves.size+savedPapers.size)+'</sup>':''}</a>`).join('')}</nav>
 <div class="head-actions">${tab!=='event'?compactSync():''}
 <button data-act="lang" class="lang" aria-label="${t('Switch to English','切换到中文')}">${ic('world',16)}<span>${t('EN','中文')}</span></button>
 </div></div>`;
 $('#foot').innerHTML=`<div class="wrap footer"><div class="tinybrand"><img width="22" height="22" alt="" src="${mark}">QuakeAtlas <span>${t('震例文库','')}</span></div>
 <p>${t('基于公开目录和科研题录整理，仅供文献研究。','An independent public research index. For literature research only.')}</p>
 ${authorHome()}<a href="${base(paths.about)}">${t('来源与方法','Methods')}</a>${linkOut(repo,'GitHub '+ic('upRight',13))}<button data-act="rss">RSS</button></div>`;
}
const narrow=matchMedia('(max-width:1024px)');
narrow.addEventListener?.('change',()=>{
 const q=$('#q');if(q)q.placeholder=narrow.matches?q.dataset.compact:q.getAttribute('aria-label')
});
function searchBox(placeholder,primary=false){
 const compact=primary?t('搜震例、文献、DOI…','Events, papers, DOI…'):t('题名、期刊、DOI…','Title, journal, DOI…');
 return `<div class="searchbox ${primary?'primary-search':''}" role="search">${ic('search',primary?22:19)}
 <input id="q" name="q" type="search" aria-keyshortcuts="/" value="${esc(search)}" placeholder="${esc(narrow.matches?compact:placeholder)}" data-compact="${esc(compact)}" aria-label="${esc(placeholder)}" autocomplete="off" autocapitalize="off" spellcheck="false" maxlength="220" enterkeyhint="search">
 ${primary?'<kbd aria-hidden="true">/</kbd>':''}<button class="primary-button" data-act="submit">${t('搜索','Search')}</button></div>`
}
function stats(){
 return [['events',t('收录震例','Events')],['article',t('期刊论文','Journal articles')],['preprint',t('预印本','Preprints')]].map(([k,title])=>`<span><strong>${fmt(meta[k]||meta.counts[k])}</strong> ${title}</span>`).join('')
}
const short=(str,n)=>str.length>n?str.slice(0,n)+'…':str;
let quickMin=query.get('quick')==='7'?7:6.5, heroEvent=null, quickPool=[], quickStamp='';
let quickTimer,shownAnchor=0,selectedId=0,quickMode='research',cancelFlight,quickReturn,holdPreview=0;
const reduce=matchMedia('(prefers-reduced-motion: reduce)');
const focusHint=()=>t('取近两年发生、近 90 天有论文或独立预印本发表的震例。先按 90 天篇数，再按 30 天篇数、主震级和发震时间排序。','Earthquakes in the last two years with research published in the last 90 days. Sorted by 90-day count, then 30-day count, preferred magnitude and origin date.');
const quickTitles=()=>({research:t('近期研究焦点','Research focus'),recent:t('近期强震','Recent quakes')});
function spotlight(){
 return `<section class="hero"><div id="hero-map" class="ocean"></div><div class="hero-shade"></div>
 <div class="wrap hero-inner"><div class="hero-copy">
 <div class="kicker">${ic('waves',24)} <span>${t('全球震例追踪','Global earthquake catalogue')}</span><b></b><span>2000 – ${t('至今','present')}</span>${compactSync()}</div>
 <h1>${t('地震与海啸文献库','Earthquake & tsunami research')}</h1>
 <div class="metrics">${stats()}</div>
 ${searchBox(t('搜震例、地名、研究方法、作者或 DOI…','Search events, methods, authors or DOI…'),true)}
 <div id="latest-quake"></div>
 </div></div>
 <div class="mapbuttons"><button data-act="map" aria-haspopup="dialog" title="${t('放大地图并查找震例','Zoom and find earthquakes')}">${ic('world',16)} ${t('全球地图','World map')}${ic('zoom',13)}</button></div>
 <div id="location-note" class="wrap" role="status"></div></section>
 <section class="quick-band" aria-label="${t('快速访问震例','Quick access to earthquakes')}">
 <div class="wrap quick-wrap"><div class="quick-caption">
  <div><h2>${ic('waves',20)}<label class="quick-order"><span>${quickTitles()[quickMode]}</span>${ic('chevron',14)}
  <select id="quick-order" aria-label="${t('快速访问排序','Quick access order')}">${Object.entries(quickTitles()).map(([key,title])=>`<option value="${key}" ${quickMode===key?'selected':''}>${title}</option>`).join('')}</select></label>
  </h2>${button('quick-help','info',t('快速访问的入选规则','Selection criteria'),'','','quick-info')}</div>
  <div class="quick-switch" role="group" aria-label="${t('快速访问震级门槛','Quick access minimum magnitude')}">
  ${[6.5,7].map(m=>`<button type="button" data-act="quick" data-value="${m}" aria-pressed="${m===quickMin}">M ≥ ${f1(m)}</button>`).join('')}</div>
 </div><div class="quick-reel">
 ${button('slide','prev',t('上一组震例','Previous events'),'data-dir="-1" aria-controls="quick-events"','','quick-arrow')}
 <div id="quick-events" aria-live="polite" aria-atomic="true"></div>
 ${button('slide','next',t('下一组震例','Next events'),'data-dir="1" aria-controls="quick-events"','','quick-arrow')}
 </div></div></section>`
}
function quickHelp(){
 showDialog(`<div class="eyebrow">${t('快速访问','Quick access')} · ${beijing(quickStamp).slice(0,10)}</div><h2 id="dialog-title">${t('哪些震例进入研究焦点？','How are events selected?')}</h2>
 <p class="dialog-intro">${focusHint()}</p>
 <p class="dialog-intro">${t('同一序列只列排名最高的震例，篇数只算该场。只统计有完整发表日期的期刊论文与独立预印本，同一研究合并计数。点击篇数即可查看清单。','One event per sequence, with its own count. Only journal articles and standalone preprints with exact publication dates count. Versions are grouped. Follow the count to see the list.')}</p>
 <p class="dialog-intro">${t('点击栏目名可切换至「近期强震」，查看近 120 天内最新一场及综合显著性、震级、时间和研究数量选出的强震。两栏均按震例页主震级筛选，最多 12 场，随目录更新。','Switch to Recent quakes to see the newest event in the last 120 days and others selected by significance, magnitude, recency and research. Both lists use the preferred magnitude, show up to 12 events and update with the catalogue.')}</p>
 <div class="actions">${linkOut('https://earthquake.usgs.gov/earthquakes/browse/significant.php',t('USGS 显著性说明','USGS definition')+ic('upRight',14),'line')}
 ${linkOut(repo+'/blob/main/docs/design.md',t('选取方法','Method')+ic('upRight',14),'line')}</div>`);
}
function syncSelection(){
 for(const a of $$('[data-act=locate]')){
   const on=Number(a.dataset.id)===selectedId;
   if(on)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current');
   a.closest('article')?.classList.toggle('located',on);
 }
 const e=byId.get(selectedId)||quickPool.find(item=>item.i===selectedId);
 const el=$('#location-note');
 if(el)el.innerHTML=e?`<a class="now-here" href="${eventURL(e.i)}">${ic('pinpoint',15)}<strong>${esc(label(e))}</strong><span>${esc(e.mt)} ${f1(e.m)}</span>${ic('upRight',14)}</a>
 ${quickReturn?`<button data-act="back-to-row">${ic('down',14)} ${t('返回所选行','Back to row')}</button>`:''}`:'';
}
function focusGlobe(e,delay=0){
 clearTimeout(quickTimer);
 if(!e||shownAnchor===e.i)return;
 const paint=()=>{
   const el=$('#hero-map');if(!el||!el.clientWidth)return;
   heroEvent=e;shownAnchor=e.i;
   const prior=el.position;
   cancelFlight?.();cancelFlight=null;
   const land=()=>{cancelFlight=null;el.position=e;el.classList.remove('turning');drawMap(el,quickPool,e,'hero')};
   if(prior&&el.querySelector('canvas')&&!reduce.matches&&Math.abs(prior.lon-e.lon)+Math.abs(prior.lat-e.lat)>.2){
     const a=el.querySelector('canvas');
     el.classList.add('turning');
     const ctx=a.getContext('2d');
     let w=a.clientWidth,h=a.clientHeight;
     cancelFlight=window.QuakeGlobe.flight(prior,e,pose=>{
       el.position=pose;
       if(w!==el.clientWidth||h!==el.clientHeight){
         w=el.clientWidth;h=el.clientHeight;
         fitCanvas(a,w,h);
       }
       if(!w||!h)return;
       ctx.clearRect(0,0,w,h);
       window.QuakeGlobe.draw(ctx,w,h,quickPool,pose,relief,true);
     },land);
   }else land();
   for(const item of $$('.focus-card'))item.classList.toggle('shown',item.dataset.id===String(e.i));
 };
 if(delay)quickTimer=setTimeout(paint,delay);else paint();
}
function locateOnGlobe(node){
 const id=Number(node.dataset.id);
 const e=byId.get(id)||quickPool.find(item=>item.i===id);
 if(!e)return;
 if(selectedId===id){navigate(node.href);return}
 const row=node.closest('.event-row');
 const clipped=scrollY>24||$('#hero-map').getBoundingClientRect().top<0;
 holdPreview=performance.now()+800;
 selectedId=id;
 quickReturn=row&&(clipped||row.parentElement.scrollTop>5)?{id,y:scrollY}:null;
 focusGlobe(e);
 syncSelection();
 setQuery();
 if(clipped)scrollTo({top:0,behavior:reduce.matches?'instant':'smooth'});
}
function scrollReel(dir){
 const box=$('#quick-events'),step=box.querySelector('.focus-card')?.offsetWidth;
 if(step)box.scrollBy({left:dir*step*Math.max(1,Math.floor(box.clientWidth/step)-1),behavior:reduce.matches?'instant':'smooth'});
}
function connectReel(box,first){
 const buttons=$$('.quick-arrow');
 function state(){
   buttons[0].disabled=box.scrollLeft<=1;
   buttons[1].disabled=box.scrollWidth-box.clientWidth-box.scrollLeft<=1;
 }
 let wheelStart;
 function snap(start){
   clearTimeout(box.snapTimer);
   box.snapTimer=setTimeout(()=>{
     if(!box.isConnected||drag)return;
     const width=box.querySelector('.focus-card')?.getBoundingClientRect().width;
     if(width){
       // A single wheel notch or short drag often covers less than half a card.
       const delta=box.scrollLeft-start,from=Math.round(start/width);
       let to=Math.round(box.scrollLeft/width);
       if(to===from&&Math.abs(delta)>=Math.min(36,width*.18))to+=Math.sign(delta);
       box.scrollTo({left:to*width,behavior:reduce.matches?'instant':'smooth'});
     }
     box.classList.remove('wheeling')
   },160);
 }
 box.onscroll=state;
 box.onwheel=ev=>{
   if(ev.ctrlKey||ev.metaKey||Math.abs(ev.deltaX)>Math.abs(ev.deltaY)||ev.shiftKey)return;
   const delta=ev.deltaY*(ev.deltaMode===1?36:ev.deltaMode===2?box.clientWidth:1);
   if((delta>0&&buttons[1].disabled)||(delta<0&&buttons[0].disabled)){
     if(box.scrollWidth>box.clientWidth+1)ev.preventDefault();
     return
   }
   ev.preventDefault();holdPreview=performance.now()+380;
   if(!box.classList.contains('wheeling'))wheelStart=box.scrollLeft;
   box.classList.add('wheeling');box.scrollLeft+=delta;
   state();snap(wheelStart);
 };
 let drag=null,blocked=false;
 box.ondragstart=ev=>ev.preventDefault();
 box.onpointerdown=ev=>{
   blocked=false;
   if(ev.pointerType==='mouse'&&ev.button===0)drag={id:ev.pointerId,x:ev.clientX,offset:box.scrollLeft};
 };
 box.onpointermove=ev=>{
   if(!drag||drag.id!==ev.pointerId||!(ev.buttons&1))return;
   if(!blocked&&Math.abs(ev.clientX-drag.x)<5)return;
   if(!blocked){
     clearTimeout(box.snapTimer);box.classList.remove('wheeling');
     box.setPointerCapture(ev.pointerId);blocked=true;
     clearTimeout(quickTimer);box.classList.add('dragging');
   }
   box.scrollLeft=drag.offset+drag.x-ev.clientX;
 };
 box.onpointerup=box.onpointercancel=box.onlostpointercapture=()=>{
   if(!drag)return;
   const start=drag.offset;drag=null;
   box.classList.remove('dragging');
   if(blocked){snap(start);holdPreview=performance.now()+280;setTimeout(()=>{blocked=false},240)}
 };
 box.onclick=ev=>{if(blocked&&ev.detail){ev.preventDefault();ev.stopPropagation()}};
 box.onkeydown=ev=>{
   const ix=$$('.quick-item',box),j=ix.indexOf(ev.target);
   if(j<0||ev.altKey||ev.ctrlKey||ev.metaKey)return;
   const to={ArrowLeft:j-1,ArrowRight:j+1,Home:0,End:ix.length-1}[ev.key];
   if(to===undefined)return;
   ev.preventDefault();ix[Math.max(0,Math.min(ix.length-1,to))]?.focus();
 };
 const restore=()=>focusGlobe(byId.get(selectedId)||quickPool.find(e=>e.i===selectedId)||first,170);
 box.onpointerleave=()=>{if(!drag&&!box.querySelector(':focus-visible'))restore()};
 box.onfocusout=ev=>{if(!box.contains(ev.relatedTarget))restore()};
 box.sizeObserver?.disconnect();
 box.sizeObserver=new ResizeObserver(state);box.sizeObserver.observe(box);
 state()
}
function quickEvents(events=quickPool,stamp=quickStamp){
 const box=$('#quick-events');
 if(!box)return;
 const keep=quickStamp!==stamp&&box.scrollLeft;
 clearTimeout(box.snapTimer);box.classList.remove('dragging','wheeling');
 quickPool=events;quickStamp=stamp;
 const research=quickMode==='research';
 const list=research?D.researchFocus(events,stamp,quickMin):D.significant(events,stamp,quickMin,12);
 const selected=events.find(e=>e.i===selectedId)||list[0]||events.find(e=>e.m>=quickMin);
 for(const b of $$('[data-act="quick"]'))b.setAttribute('aria-pressed',String(+b.dataset.value===quickMin));
 $('.quick-order span').textContent=quickTitles()[quickMode];
 box.innerHTML=list.map(e=>{
  const count=D.recentCount(e,stamp),title=esc(label(e)+' · '+e.mt+' '+f1(e.m)+' · '+e.d);
  return `<article class="focus-card" data-id="${e.i}">
  <a class="quick-item" data-id="${e.i}" href="${eventURL(e.i)}" data-act="locate" title="${t('在地球上定位','Locate on globe')} · ${title}" draggable="false">
  <strong class="quick-mag ${e.m>=7?'strong':''}"><small>${esc(e.mt)}</small>${f1(e.m)}</strong>
  <b>${esc(label(e))}</b></a>
  <a class="focus-open" href="${eventURL(e.i)}" title="${title}" aria-label="${t('查看震例','Open event')} · ${title}">${ic('upRight',15)}</a>
  <div class="focus-stat"><time datetime="${e.d}">${e.d.replaceAll('-','.')}</time>
  ${count?`<a href="${eventURL(e.i)}?kind=research&days=90#catalog" aria-label="${t('近 90 天 '+fmt(count)+' 篇','90d '+fmt(count)+(count===1?' paper':' papers'))} · ${title}" title="${t('查看近 90 天的论文和独立预印本','Papers and preprints from the last 90 days')}">${t('近 90 天 ','90d ')}<b>${fmt(count)}</b>${t(' 篇',count===1?' paper':' papers')}</a>`:''}</div></article>`
 }).join('')||`<p>${t('本期暂无符合条件的震例，可以调整震级或切换栏目。','No qualifying events. Try another threshold or list.')}</p>`;
 for(const [i,card] of $$('.focus-card',box).entries()){
   card.onpointerenter=ev=>{if(ev.pointerType==='mouse'&&!ev.buttons&&performance.now()>holdPreview)focusGlobe(list[i],165)};
   card.onfocusin=ev=>{if(ev.target.matches(':focus-visible'))focusGlobe(list[i])};
 }
 box.scrollLeft=keep||0;
 const card=box.querySelector('.focus-card[data-id="'+selectedId+'"]');
 if(card&&!keep&&card.offsetLeft+card.clientWidth>box.clientWidth+1)box.scrollLeft=card.offsetLeft;
 connectReel(box,list[0]);
 shownAnchor=0;
 if(selected)focusGlobe(selected);
 syncSelection();
}
function fitCanvas(canvas,w,h){
 const dpr=Math.min(2,devicePixelRatio||1);
 canvas.width=w*dpr;canvas.height=h*dpr;
 canvas.style.width=w+'px';canvas.style.height=h+'px';
 const ctx=canvas.getContext('2d');ctx.setTransform(dpr,0,0,dpr,0,0);
 return ctx;
}
function drawMap(el,events,anchor,kind='hero'){
 if(!el||!el.clientWidth||!anchor)return;
 const isHero=kind==='hero', w=el.clientWidth,h=el.clientHeight;
 if(!h)return;
 const a=document.createElement('canvas');a.setAttribute('aria-hidden','true');
 const ctx=fitCanvas(a,w,h);
 let points=[],spot;
 if(isHero){
   ({points,spot}=window.QuakeGlobe.draw(ctx,w,h,events,anchor,relief));
 }else{
 const scale=Math.max(w/50,h/32);
 const center=anchor.lon;
 const ox=w/2,oy=h/2,latitude=anchor.lat;
 const top=Math.max(h-180*scale,Math.min(oy+(latitude-90)*scale,0));
 const y0=top+scale*90;
 const left=ox-(center+180)*scale;
 const width=scale*360;
 const xof=lon=>{let x=left+(lon+180)*scale;while(x<0)x+=width;while(x>w&&x-width>=0)x-=width;return x};
 const yof=lat=>y0-lat*scale;
 const texture=window.QuakeGlobe.terrain(relief);
 for(let x=left-width*2;x<w;x+=width){
   if(x+width<0)continue;
   if(texture)ctx.drawImage(texture.canvas,x,top,width,180*scale);
 }
 if(!texture){ctx.fillStyle='#edeae2';ctx.fillRect(0,0,w,h)}
 ctx.beginPath();
 const step=10;
 for(let v=-180;v<180;v+=step){let x=xof(v);ctx.moveTo(x,0);ctx.lineTo(x,h)}
 for(let v=-90;v<90;v+=step){let y=yof(v);ctx.moveTo(0,y);ctx.lineTo(w,y)}
 ctx.lineWidth=.65;ctx.strokeStyle='rgba(82,65,49,.26)';ctx.stroke();
 for(const e of [...events].sort((a,b)=>a.m-b.m)){
   const x=xof(e.lon),y=yof(e.lat);
   if(x<0||y<0||x>w||y>h||e.i===anchor.i)continue;
   const r=Math.max(1,Math.pow(Math.max(e.m-4.3,.5),1.95)*.27);
   const emph=e.m>=7.5;
   ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);
   ctx.fillStyle=emph?'#a82c15':e.m>=7?'#dd4619':e.m>=6.4?'rgba(199,70,15,.86)':'rgba(125,63,29,.62)';
   ctx.fill();
   if(emph){ctx.strokeStyle='rgba(177,48,17,.85)';ctx.lineWidth=1;ctx.beginPath();ctx.arc(x,y,r+2,0,Math.PI*2);ctx.stroke()}
   points.push([x,y,r,e]);
 }
 spot=[xof(anchor.lon),yof(latitude)];
 }
 // Refining terrain and resizing change the pixels under the active pin.
 // Keep its link, focus and label animation intact for the same event.
 const prior=el.querySelector('.mappin');
 const same=spot&&prior?.href===eventURL(anchor.i);
 if(same)el.querySelector('canvas').replaceWith(a);
 else el.replaceChildren(a);
 if(spot){
  const [x,y]=spot;
  const tag=same?prior:document.createElement('a');
  if(isHero)tag.style.setProperty('--pin-width',Math.max(134,w-x-(w<=980?36:65))+'px');
  tag.style.left=x+'px';tag.style.top=y+'px';
  if(!same){
   tag.className='mappin '+(isHero?'hero-pin':'localpin');
   tag.href=eventURL(anchor.i);
   tag.innerHTML=`<i></i>${isHero?`<span><b>${esc(label(anchor))} ${ic('upRight',14)}</b><small>${esc(anchor.mt)} ${f1(anchor.m)} · ${anchor.d.replaceAll('-','.')}</small></span>`:''}`;
   tag.setAttribute('aria-label',label(anchor)+' '+anchor.mt+' '+f1(anchor.m)+' '+anchor.d);
   el.append(tag)
  }
 }
 let pop=el.querySelector('.maphint');
 if(!pop){
   pop=document.createElement('a');pop.className='maphint';pop.tabIndex=-1;el.append(pop);
 }
 pop.hidden=true;
 function locate(evt){
   const rect=a.getBoundingClientRect(),x=evt.clientX-rect.left,y=evt.clientY-rect.top;
   let best=12,pick;
   for(const [u,v,r,e]of points){
     const d=Math.hypot(x-u,y-v)-r*.55;if(d<best){best=d;pick=e}
   }
   if(!pick){pop.hidden=true;return}
   pop.href=eventURL(pick.i);pop.innerHTML=`<b>${esc(label(pick))} ↗</b><small>${pick.d} · ${pick.mt} ${f1(pick.m)}</small>`;
   pop.style.left=Math.max(5,Math.min(x+8,w-204))+'px';pop.style.top=Math.max(6,Math.min(y-55,h-63))+'px';pop.hidden=false;
   return pick;
 }
 a.addEventListener('pointermove',ev=>{if(ev.pointerType!=='touch')a.style.cursor=locate(ev)?'pointer':'default'});
 a.addEventListener('pointerleave',ev=>{if(ev.pointerType!=='touch')pop.hidden=true});
 a.addEventListener('click',ev=>{const e=locate(ev);if(e&&ev.pointerType!=='touch')navigate(eventURL(e.i))});
}
const terrainURL=name=>base(name)+new URL(mark).search;
const relief=window.QuakeGlobe.loadRelief(terrainURL('relief-preview.webp'),terrainURL('relief.webp'));
const observers=[];
relief.addEventListener('load',()=>{for(const {paint} of observers)paint()});
window.addEventListener('online',relief.recover);
function observeMap(el,list,anchor,kind){
 if(!el)return;
 let prev=el.firstElementChild?[el.clientWidth,el.clientHeight,relief.image?.naturalWidth].join('/'):'';
 const paint=()=>{
   if(!el.isConnected)return;
   const size=[el.clientWidth,el.clientHeight,relief.image?.naturalWidth].join('/');
   if(size===prev)return;
   prev=size;
   if(kind==='hero'){
     // The next flight frame samples the current size and relief. Keep the same canvas until landing.
     if(el.classList.contains('turning'))return;
     el.position=heroEvent;
     drawMap(el,quickPool,heroEvent,kind);
   }else drawMap(el,list,anchor,kind);
 };
 const observer=new ResizeObserver(paint);
 observer.observe(el);observers.push({observer,el,paint});paint();
}
function tidyMaps(){
 for(let i=observers.length-1;i>=0;i--){
   if(observers[i].el.isConnected)continue;
   observers[i].observer.disconnect();observers.splice(i,1);
 }
}

function coord(x,ns){return Math.abs(x).toFixed(2)+'°'+(ns?(x>=0?'N':'S'):(x>=0?'E':'W'))}
function tabstrip(vals,key,on,cls='tabs'){
 return `<div class="${cls}">${vals.map(([id,s,n])=>`<button data-act="${key}" data-value="${id}" aria-pressed="${id===on}">${s}${n!==undefined?`<small>${fmt(n)}</small>`:''}</button>`).join('')}</div>`;
}
function select(id,display,choices,selected,icon=''){
 const label=choices.find(([k])=>String(k)===String(selected))?.[1]||display;
 const concise={impact:'IF ↓',cas:t('中科院优先','CAS 1 first'),jcr:'JCR Q1 ↑',volume:t('篇数 ↓','Papers ↓'),journal:t('刊名 A–Z','A–Z'),old:t('最早发表','Oldest'),latest:t('发表时间','Newest'),added:t('收录时间','Added ↓'),notes:t('导读优先','Notes'),id:t('最新编号','ID ↓'),papers:t('论文最多','Papers ↓'),activity:t('90 天篇数 ↓','90d ↓'),largest:t('震级最高','Mag. ↓'),new:t('文献最新','Latest')};
 const tiny=id==='sort'?(concise[selected]||(tab==='home'?t('时间','Newest'):label)):
   id==='method'&&tab==='home'&&!selected?t('方向','Topic'):null;
 return `<label class="select ${selected?'chosen':''}">${icon?ic(icon,15):''}<span>${tiny?`<span class="full-selector">${esc(label)}</span><span class="small-selector">${esc(tiny)}</span>`:esc(label)}</span>${ic('chevron',14)}
 <select id="${id}" name="${id}" aria-label="${esc(display)}"><option value="">${display}</option>${choices.map(([k,val])=>`<option value="${esc(k)}" ${String(k)===String(selected)?'selected':''}>${esc(val)}</option>`).join('')}</select></label>`;
}
const years=()=>{
 const last=new Date().getUTCFullYear();
 return Array.from({length:last-2000+1},(_,i)=>[String(last-i),String(last-i)]);
};
const methods=()=>Object.entries(topics);
function pager(count,size){
 const total=Math.ceil(count/size);if(total<2)return '';
 const nums=[1,...[pageNo-1,pageNo,pageNo+1].filter(n=>n>1&&n<total),total];
 return `<div class="pager">${button('page','prev',t('上一页','Previous'),`data-page="${pageNo-1}" ${pageNo<=1?'disabled':''}`)}
 ${nums.map((n,i)=>(i&&n>nums[i-1]+1?'<span>…</span>':'')+`<button data-act="page" data-page="${n}" ${pageNo===n?'aria-current="page"':''}>${n}</button>`).join('')}
 ${button('page','next',t('下一页','Next'),`data-page="${pageNo+1}" ${pageNo>=total?'disabled':''}`)}</div>`;
}
let compileSearch;
function eventMatch(e,q){return !q||compileSearch(q).event(e)}
function searchTokens(){
 if(!search)return '';
 const plan=compileSearch(search);
 const {words,parts,research,place,journal:found,id}=plan;
 if(plan.title&&plan.forRows(pickerRows).mode==='title')return `<div class="query-parts"><span>${t('完整题名','Full title')}</span><strong>${t('精确匹配','Exact match')}</strong></div>`;
 if(found){
  const title=found.issn?'ISSN '+found.title:found.title;
  const china=title==='中国地震'?`<a href="${base('?scope=all&region=cn#catalog')}">${t('浏览中国震例','Earthquakes in China')} ${ic('arrow',13)}</a>`:'';
  return `<div class="query-parts">${found.optional?`<span>${t('按关键词检索','Keyword search')}</span><button type="button" data-act="only-title">${t('只看期刊','Journal only')} · ${esc(title)} ${ic('arrow',13)}</button>`:`<span>${t('按期刊检索','Matching journal')}</span><strong>${esc(title)}</strong>${china}`}</div>`
 }
 if(id)return `<div class="query-parts"><span>DOI</span><strong>${esc(id)}</strong></div>`;
 if(words.length<2||words.length>7||(!research&&!place))return '';
 const eventYear=place&&parts.some(x=>x.date);
 const label=eventYear?t('震例时间与关键词','Event date and terms'):t('同时包含','All terms');
 return `<div class="query-parts"><span>${label}</span>${words.map((word,i)=>`<button type="button" data-act="remove-word" data-index="${i}" aria-label="${t('移除','Remove')} ${esc(word)}"><span>${esc(word)}</span>${ic('close',13)}</button>`).join('')}</div>`
}
function focusList(e){return e.n>0||!!e.finite||e.m>=7.5||e.f&&e.m>=5.5||Date.parse(meta.at)-Date.parse(e.u)<7*86400000}
function eventRows(){
 const includeObserved=!!search&&compileSearch(search).parts.some(x=>x.model);
 const list=atlas.filter(e=>(tab!=='shelf'||saves.has(e.i))&&(scope!=='focus'||focusList(e)||includeObserved||method==='comet'&&e.comet||method==='geoscope'&&e.waveArchive||method==='pmel'&&e.pmel||method==='sea-series'&&e.seaSeries||['coseis','aria','gsi','nisar','nglOffsets'].includes(method)&&e[method]||method==='s2'&&e.s2||method==='esm'&&e.esm||method==='nied'&&e.nied||method==='nz-slip'&&e.nzSlip)&&(scope!=='ocean'||e.w||e.g.tsunami)&&(scope!=='with'||paperCount(e)>0)
  &&(!region||(region==='cn'?e.cn:!e.cn))&&(!year||e.d.startsWith(year)||e.u.startsWith(year))&&(!mag||Math.max(...e.alt)>=Number(mag))
  &&(!method||(method==='usgs-model'?e.finite:method==='comet'?e.comet:method==='geoscope'?e.waveArchive:method==='pmel'?e.pmel:method==='sea-series'?e.seaSeries:['coseis','aria','gsi','nisar','nglOffsets'].includes(method)?e[method]:method==='s2'?e.s2:method==='esm'?e.esm:method==='nied'?e.nied:method==='nz-slip'?e.nzSlip:method==='bp-figure'?e.imaging:e.g[method]))&&eventMatch(e,search));
 if(tab==='shelf'&&!sort)list.sort((a,b)=>Number(updatedResearch(b))-Number(updatedResearch(a)));
 if(sort==='papers')list.sort((a,b)=>paperCount(b)-paperCount(a));
 if(sort==='activity')list.sort((a,b)=>D.recentCount(b,meta.at)-D.recentCount(a,meta.at));
 if(sort==='id')list.sort((a,b)=>b.i-a.i);
 if(sort==='largest')list.sort((a,b)=>b.m-a.m);
 if(sort==='new')list.sort((a,b)=>b.new.localeCompare(a.new));
 return list
}
// Distinguishable intervals and numeric labels. The symbol is ordinal and
// does not encode felt intensity, radius, damage or a common magnitude scale.
function magnitudeClass(m){
 return m>=8?'great':m>=7.5?'large':m>=7?'major':m>=6.5?'mid':m>=6?'strong':m>=5.5?'moderate':m>=5?'light':'small'
}
function listRow(e){
 const follow=star(e.i);
 const brief=(e.k.report||0)+(e.k.data||0)+(e.k.conference||0);
 const detail=`<span class="row-meta">${e.d.replaceAll('-','.')}<i></i>${abbr(e.i)}</span>`;
 const url=eventURL(e.i)+(method==='bp-figure'&&e.imaging?'#imaging':['comet','usgs-model','geoscope','pmel','sea-series','coseis','aria','gsi','nisar','nglOffsets','s2','esm','nied','nz-slip'].includes(method)||search&&compileSearch(search).parts.some(x=>x.model)?'#observations':'');
 const locate=tab==='home';
 const selected=locate&&e.i===selectedId;
 const help=t('点选定位，再点查看震例','Select to locate, select again for details');
 return `<article class="event-row${selected?' located':''}"><a class="ev-link" href="${url}" ${locate?`data-act="locate" data-id="${e.i}" title="${help}" ${selected?'aria-current="location"':''}`:''}>
 <div class="e-mag ${magnitudeClass(e.m)}"><i aria-hidden="true"></i><span><small>${e.mt}</small>${f1(e.m)}</span></div>
 <div class="event-title"><h3>${esc(label(e))}${e.imaging?`<span class="bp-tag" title="${t('反投影图解','Back-projection plot')}">${ic('waves',13)} BP</span>`:''}${updatedResearch(e)?`<span class="unseen-tag">${t('有更新','Updated')}</span>`:''}${e.w?`<span title="${t('有 NOAA 海啸记录','NOAA tsunami record')}" class="wavebadge">${ic('tsunami',17)}</span>`:''}</h3>
 <p>${esc(english?e.z:e.e)}</p>${detail}</div>
 <div class="e-date"><b>${e.d.replaceAll('-','.')}</b><small>${abbr(e.i)}</small></div>
 <div class="e-count">${sort==='activity'?`<strong>${D.recentCount(e,meta.at)}</strong>${t(' 篇','')}<small>${t('近 90 天','Last 90d')}</small>`:e.k.article?`<strong>${fmt(e.k.article)}</strong>${t(' 篇',e.k.article===1?' article':' articles')}${e.k.preprint?`<small>${fmt(e.k.preprint)} ${t('预印本','preprints')}</small>`:''}`:e.k.preprint?`<strong>${fmt(e.k.preprint)}</strong>${t(' 篇','')}<small>${t('仅预印本','Preprints only')}</small>`:brief?`<strong>${brief}</strong>${t(' 份','')}<small>${t('其他资料','Other items')}</small>`:`<small>${t('暂无匹配','No matches')}</small>`}</div>
 ${locate?'':ic('next',16)}</a>${locate?`<a class="event-open" href="${url}" aria-label="${t('查看震例','Open event')} · ${esc(label(e))}" title="${t('查看震例与文献','Open event and papers')}">${ic('upRight',17)}</a>`:''}${follow}</article>`
}
const usgsHome='https://earthquake.usgs.gov/earthquakes/map/';
const wirePeriods={1:'day',7:'week',30:'month'};
const wireName=n=>Number(n)===1?t('24 小时','24 h'):t(n+' 天',n+' days');
const wireURL=id=>'https://earthquake.usgs.gov/earthquakes/eventpage/'+enc(id);
// Each USGS time range has its own cache and request. A slow response from
// a different range must never paint over the one the reader just selected.
const feeds=new Map();
let showLive=false,liveDays=1,liveTimer;
function wireState(days){
 if(!feeds.has(days))feeds.set(days,{report:null,busy:false,error:false,at:0});
 return feeds.get(days)
}
function feedAge(days){return Date.now()-(wireState(days).report?.stamp||0)}
function currentBulletins(days){
 const now=Date.now();
 return wireState(days).report?.events.filter(e=>now-e.time<days*86400000)||[]
}
function wireMatch(id){return atlas.find(e=>e.ids?.includes(id))}
function latestQuake(){
 const slot=$('#latest-quake');if(!slot)return;
 const fromAtlas=quickPool.filter(e=>e.m>=6.5).sort((a,b)=>(b.origin||b.u).localeCompare(a.origin||a.u))[0];
 const feed=[...feeds.values()].map(x=>x.report).filter(v=>v&&Date.now()-v.stamp<15*60000)
    .sort((a,b)=>b.stamp-a.stamp).find(v=>v.events.some(e=>e.m>=6.5));
 const newest=feed?.events.find(e=>e.m>=6.5);
 const match=newest&&wireMatch(newest.id);
 const early=newest&&!match&&(!fromAtlas||newest.time>Date.parse(fromAtlas.origin||fromAtlas.u+'T00:00:00Z'));
 const item=early?newest:fromAtlas;
 if(!item){slot.replaceChildren();return}
 const name=early?item.place||coord(item.lat,true)+' '+coord(item.lon,false):label(item);
 const when=early?beijing(item.time).slice(5):(item.origin?beijing(item.origin).slice(5):item.d.slice(5).replace('-','.'));
 const href=early?wireURL(item.id):eventURL(item.i);
 const prefix=early?'USGS · '+t('新速报','New report'):t('最新强震','Latest M6.5+');
 const content=`<span class="quake-label">${ic('waves',16)}${prefix}</span>
  <a class="quake-one" href="${href}" ${early?'target="_blank" rel="noopener noreferrer"':'data-act="locate" data-id="'+item.i+'"'}
   title="${esc(name)} · ${early?t('打开 USGS 原始速报','Open USGS report'):t('在地图上定位','Locate on globe')}">
   <strong>${esc(item.mt)} ${f1(item.m)}</strong><b>${esc(name)}</b><time title="${when} · UTC+8">${when.slice(0,5)}<span>${when.slice(5)}</span></time>${ic(early?'upRight':'pinpoint',14)}</a>
   <button data-act="open-wire">USGS ${t('速报','feed')} ${ic('down',13)}</button>`;
 if(slot.rendered!==content&&!slot.contains(document.activeElement)){slot.innerHTML=content;slot.rendered=content}
}
function liveBadge(){
 latestQuake();
 const b=$('[data-act=changes][data-value=live]');
 if(!b)return;
 const n=feedAge(1)<15*60000&&!wireState(1).error?currentBulletins(1).filter(e=>e.m>=6.5).length:0;
 b.classList.toggle('strong-day',n>0);
 b.title=n?t('24 小时内 M ≥ 6.5 速报有 '+n+' 场','M 6.5+ in past 24 hours: '+n):t('查看美国地质调查局过去 24 小时、7 天或 30 天的速报','USGS reports over 24 hours, 7 days or 30 days');
}
function liveCards(){
 const {report,error:liveError}=wireState(liveDays);
 const fallback=linkOut(usgsHome,t('打开 USGS 地图','Open USGS map')+ic('upRight',13),'more');
 if(!report){
   return liveError?`<p class="caption">${t('USGS 速报暂不可用，震例目录仍可查询。','USGS is unavailable. The catalogue remains accessible.')} ${fallback}</p>
   <button class="line" data-act="live-retry">${t('重试','Retry')}</button>`:
   `<p class="caption">${t('正在核对 USGS 速报…','Checking the USGS feed…')}</p>`
 }
 const known=new Map();
 for(const e of atlas)for(const id of e.ids||[])known.set(id,e);
 const stamp=beijing(report.stamp).slice(5);
 const stale=liveError||feedAge(liveDays)>15*60000;
 const feed=currentBulletins(liveDays);
 return `<p class="caption wire-note">${t('过去 ','Past ')}${wireName(liveDays)} · ${feedAge(liveDays)<2*3600000?fmt(feed.length)+' '+t('场','events'):t('数据过期','Expired')} · ${t('北京时间','UTC+8')}<br>${t('来源时间','USGS feed')} ${stamp}${stale?' · '+t('同步延迟','Delayed'):''}</p>
 ${feedAge(liveDays)<2*3600000?feed.map(e=>{
   const match=known.get(e.id);
   const geo=coord(e.lat,true)+' '+coord(e.lon,false);
   const title=esc(match?label(match):e.place||geo);
   const external='https://earthquake.usgs.gov/earthquakes/eventpage/'+enc(e.id);
   const dt=new Date(e.time).toISOString();
   return `<article class="wire-row" data-wire="${esc(e.id)}">
    <div class="wire-meta"><time datetime="${dt}">${beijing(e.time).slice(5)}</time>${linkOut(external,'USGS '+ic('upRight',13),'wire-usgs')}</div>
    <div class="wire-entry"><strong class="quick-mag ${e.m>=6.5?'strong':''}"><small>${esc(e.mt)}</small>${f1(e.m)}</strong>
    ${match?`<a href="${eventURL(match.i)}">${title} ${ic('arrow',14)}</a>`:linkOut(external,title)}</div>
    <p>${geo}${e.depth!==null?' · '+f1(e.depth)+' km':''}<br>${e.reviewed?t('USGS 已复核','USGS reviewed'):t('自动解，待复核','Automatic solution')} · ${match?abbr(match.i):t('暂未匹配本库编号','No atlas ID matched')}</p></article>`
 }).join('')||`<p class="caption">${t('该时段内暂无符合条件的速报。','No matching reports in this time window.')}</p>`:fallback}
 <p class="caption wire-note">${t('USGS 速报可能修订。仅按机构编号匹配，速报不计入文献统计。','USGS solutions may change. Matched by agency ID only. These reports are excluded from library totals.')}</p>`;
}
function paintWire(){
 const box=$('#live-feed');
 if(!box)return;
 const old=box.querySelector('.wire-row');
 const first=old&&[...box.querySelectorAll('.wire-row')].find(n=>n.getBoundingClientRect().bottom>box.getBoundingClientRect().top);
 const shift=first?.getBoundingClientRect().top,prior=box.scrollTop;
 const active=box.contains(document.activeElement)?document.activeElement:null;
 const id=active?.closest('.wire-row')?.dataset.wire;
 if(old&&window.getSelection()?.toString()&&box.contains(window.getSelection()?.anchorNode))return;
 box.innerHTML=liveCards();
 if(first&&prior>5){
   const anchor=box.querySelector('[data-wire="'+first.dataset.wire+'"]');
   box.scrollTop=anchor?box.scrollTop+anchor.getBoundingClientRect().top-shift:prior
 }
 if(active&&active!==box){
   const keep=id&&[...box.querySelectorAll('[data-wire="'+id+'"] a')].find(a=>a.href===active.href);
   (keep||box).focus({preventScroll:true});
 }
}
async function fetchLive(force=false,days=showLive?liveDays:1){
 const state=wireState(days);
 if(tab!=='home'||document.hidden||state.busy||(!force&&Date.now()-state.at<(days===1?48000:days===7?112000:288000)))return;
 state.at=Date.now();state.busy=true;
 const ctl=new AbortController(),timer=setTimeout(()=>ctl.abort(),days===1?7500:15000);
 try{
   const url='https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_'+wirePeriods[days]+'.geojson';
   const res=await fetch(url,{credentials:'omit',referrerPolicy:'no-referrer',redirect:'error',signal:ctl.signal});
   if(!res.ok)throw Error('USGS '+res.status);
   const feed=D.bulletin(await res.json(),Date.now(),days);
   if(!state.report||feed.stamp>=state.report.stamp)state.report=feed;
   state.error=false;
 }catch{state.error=true}
 finally{state.busy=false;clearTimeout(timer)}
 if(tab!=='home')return;
 liveBadge();
 if(showLive&&days===liveDays)paintWire();
}
function latestCard(p){
 let e=byId.get(p.events[0]);
 if(!e)return '';
 return `<article class="latest"><div><a href="${eventURL(e.i)}" class="new-event">${esc(label(e))}</a><time>${esc(p.date)}</time></div>
 <a class="latest-title" href="${eventURL(e.i,p.id)}">${esc(pTitle(p))}</a><div class="journal">${p.kind==='preprint'?badge(p.kind):''}${journals.venue(p,'rail')}</div></article>`
}
const needsReview=()=>!meta.at||Date.now()-Date.parse(meta.at)>45*60000;
function compactSync(){
 const stamp=beijing(meta.at).slice(5),stale=needsReview();
 const hint=t('本版最近一次文献综合检索，约每 30 分钟一轮。查看重点来源快查和更新记录。','Latest published literature search, about every 30 minutes. See priority feeds and checks.');
 return `<a class="brief-sync" href="${base(paths.about)}#checks" title="${hint}"><i class="${stale?'stale':''}"></i>${stale?t('文献检索待更新','Search delayed'):t('文献检索','Last search')} <time datetime="${esc(meta.at)}">${stamp}</time> ${t('北京','UTC+8')}</a>`
}
function lastSync(){
 const missing=Object.values(meta.sources).filter(s=>s.status&&s.status!=='ok').length;
 const stale=needsReview();
 return `<a class="sync" href="${base(paths.about)}#checks"><i class="${stale?'stale':''}"></i>${t('文献检索','Last search')} ${beijing(meta.at).slice(5)} ${t('北京','UTC+8')}${stale?` · ${t('待更新','Stale')}`:missing?` · ${missing} ${t('项需留意','notices')}`:''}</a>`;
}
function home(){
 $('#main').innerHTML=spotlight()+`<div class="wrap layout">
  <section id="catalog" class="directory"><div id="edits"></div><div id="results" aria-live="polite"></div></section>
  <aside class="rail" id="latest"></aside></div>`;
 quickEvents(atlas,meta.at);
 observeMap($('#hero-map'),atlas,heroEvent,'hero');
 renderEventDirectory();showLatest();
 // Live data is supplementary and must never block the map or catalogue.
 if(showLive)fetchLive();
 else if(!navigator.connection?.saveData)liveTimer=setTimeout(()=>fetchLive(),4500);
}
function showLatest(){
 const area=$('#latest');if(!area)return;
 const oldBox=area.querySelector('.news-window');
 if(oldBox)area.positions.set(oldBox.dataset.pane,oldBox.scrollTop);
 else area.positions=new Map();
 const pane=showLive?String(liveDays):'papers';
 const previous=area.positions.get(pane)||0;
 const more=showLive?linkOut(usgsHome,'USGS '+ic('upRight',15),'more'):
   `<a class="more" href="${base(paths.library+'&days=30&kind=research&method=core')}">${t('更多','More')}${ic('arrow',15)}</a>`;
 const title=showLive?t('USGS 速报','USGS reports'):t('最新发表','Published');
 const periods=Object.keys(wirePeriods).map(k=>[k,wireName(k)]);
 area.innerHTML=`<div class="aside-top"><h2>${ic('papers',21)}${t('最新动态','Latest')}</h2>${more}</div>
 <div class="change-tabs">
  ${tabstrip([['latest',t('最新发表','Published')],['live',t('USGS 速报','USGS feed')]],'changes',showLive?'live':'latest')}
 </div>
 ${showLive?`<div class="wire-pick">${tabstrip(periods,'wire-period',String(liveDays),'wire-ranges')}<span>M ≥ 4.5</span></div>`:
 `<p class="caption">${t('震源、形变、地震波与海啸 · 含预印本','Sources, geodesy, waves and tsunamis')}</p>`}
 <div id="${showLive?'live-feed':'recent-feed'}" class="news-window" data-pane="${pane}" tabindex="0" role="region" aria-label="${title}">
 ${showLive?liveCards():recentRows.slice(0,24).map(latestCard).join('')||`<a class="more" href="${base(paths.library)}">${t('进入文献检索','Browse research')} →</a>`}
 </div><div class="aside-bottom">${lastSync()}</div>`;
 area.querySelector('.news-window').scrollTop=previous;
 liveBadge()
}
function renderEventDirectory(){
 const list=eventRows(),size=15,isHome=tab==='home';
 pageNo=Math.min(pageNo,Math.max(1,Math.ceil(list.length/size)));
 const options=[['focus',t('重点','Selected')],['all',t('全部','All')],['with',t('有论文','Papers')],['ocean',t('海啸','Tsunamis')]];
 const filt=region||year||mag||sort||method||search;
 $('#edits').innerHTML=`${isHome?`<div class="catalog-top"><div class="ttl"><h2>${ic('layers',22)}${t('震例目录','Events')}</h2><span class="count">${fmt(list.length)}</span>
  <button class="pair-open" data-act="pair" aria-haspopup="dialog" title="${t('比较两场地震的研究方向和共同文献','Compare topics and shared papers for two events')}">${ic('compare',16)}${t('震例对读','Compare')}</button></div>
  ${tabstrip(options,'scope',scope)}</div>`:''}
 <div class="toolbar">${select('region',t('地区','Region'),[['cn',t('中国','China')],['other',t('其他地区','Other regions')]],region)}
 ${select('year',t('年份','Year'),years(),year)}
 ${select('mag',t('震级','Size'),['5','6','6.5','7','7.5','8'].map(m=>[m,'M ≥ '+m]),mag)}
 ${select('method',t('研究方向','Topic'),[['bp-figure',t('反投影图解 · 56 场','Back-projection plots · 56')],['usgs-model',t('USGS 有限断层模型','USGS finite-fault models')],['coseis',t('JPL COSEIS 卫星形变','JPL COSEIS displacement')],['aria',t('JPL ARIA 应急观测','JPL ARIA response data')],['nisar',t('NISAR 形变文件','NISAR displacement files')],['nglOffsets',t('NGL · GNSS 地震观测','NGL · GNSS earthquake observations')],['gsi',t('日本 GSI 大地测量','Japan GSI geodesy')],['s2',t('Sentinel-2 光学偏移','Sentinel-2 optical offsets')],['esm',t('ESM 强震动台站','ESM strong-motion stations')],['nied',t('日本 NIED 震源反演','Japan · NIED inversions')],['nz-slip',t('新西兰 GeoNet 滑移模型','NZ · GeoNet slip models')],['geoscope',t('GEOSCOPE 波形包','GEOSCOPE waveforms')],['comet',t('COMET 雷达响应','COMET InSAR responses')],['pmel',t('NOAA 海啸专题','NOAA event studies')],['sea-series',t('海啸观测时间序列','Tsunami time series')],...methods()],method)}
 ${filt?button('reset','close',t('清空筛选','Clear filters'),'',t('清空筛选','Clear filters'),'small-clear directory-reset'):''}
 ${select('sort',t('发震时间','Newest events'),[['id',t('最新编号','Newest IDs')],['papers',t('论文最多','Most papers')],['activity',t('近 90 天发表最多','Most in 90 days')],['largest',t('震级最高','Largest')],['new',t('文献最新','Latest paper')]],sort,'sort')}</div>`;
 let part=list.slice((pageNo-1)*size,pageNo*size);
 const helper=isHome&&search?`<a class="search-deeper" href="${base('?tab=library&q='+enc(search))}">${ic('search',15)}${t('在全部论文中搜索','Find in all papers')} “${esc(short(search,47))}” ${ic('arrow',16)}</a>`:'';
 const empty=blank(t('没有匹配的震例','No matching events'),t('可换用另一种地名、UTC 日期或震例编号，或搜索论文标题、作者与 DOI。','Try a different place name, UTC date or event ID, or search articles by title, author or DOI.'),isHome)+(isHome?linkOut(repo+'/issues/new?template=event.yml',t('建议补录震例','Suggest an earthquake')+ic('upRight'),'search-deeper'):'');
 $('#results').innerHTML=(sort==='id'?`<p class="caption order-caption">${t('编号按收录顺序递增。补录历史地震也会取得新编号，日期仍显示发震时间。','IDs follow accession order, including historical additions. Dates show the earthquake origin.')}</p>`:'')+helper+(part.length?`<div class="table-head"><span>${t('震级','Mag.')}</span><span>${t('震例','Location')}</span><span>${t('北京日期 / 编号','Date (UTC+8) / ID')}</span><span>${t('文献','Works')}</span></div>
 <div class="result-list" ${isHome?'tabindex="0" role="region" aria-label="'+t('震例列表','Earthquake list')+'"':''}>${part.map(listRow).join('')}</div>${pager(list.length,size)}
 <p class="hint">${t('日期按北京时间显示。重点包括近 7 天新震、已有资料或 USGS 有限断层模型的震例、重点追踪事件和 7.5 级以上大震。','Dates are UTC+8. Selected events include the last 7 days, those with research or USGS finite-fault models, curated cases and events of magnitude 7.5 or higher.')} <a href="${base(paths.about)}">${t('收录口径','Coverage')} ↗</a></p>`:empty);
}
function blank(title,txt,reset=false){return `<div class="blank">${ic('book',28)}<h3>${title}</h3><p>${txt}</p>${reset?`<button class="line" data-act="reset">${t('清除筛选','Clear filters')}</button>`:''}</div>`}
const joinTopics=p=>p.tags.map(k=>topics[k]).join(' / ');
const stored=new Map();
function loadPaperList(i){
 const task=stored.get(i)||read('e/'+i+'/papers.json').then(reconcile).catch(e=>{
   if(stored.get(i)===task)stored.delete(i);
   throw e
 });
 stored.delete(i);stored.set(i,task);
 if(stored.size>14)stored.delete(stored.keys().next().value);
 return task
}
// Fetch only the followed event files or the shards containing the saved DOIs.
// A full index is still available for large collections and older browsers.
let shelfRows=null,loadSequence=0;
async function shelfSubset(view){
 if(ready)return null;
 if(view==='updates'){
  const ids=[...saves].filter(i=>byId.get(i)?.n);
  if(ids.length>12||ids.reduce((n,i)=>n+byId.get(i).n,0)>7200)return null;
  const pages=await Promise.all(ids.map(loadPaperList));
  if(pages.some((p,i)=>p.length!==byId.get(ids[i]).n))return null;
  return [...new Map(pages.flat().map(p=>[p.id,p])).values()]
 }
 return byIdentifier(savedPapers)
}
async function byIdentifier(keys){
 if(!keys.size)return [];
 if(keys.size>32||!window.crypto?.subtle)return null;
 const index=await read('bookmarks.json');
 const parts=await Promise.all([...keys].map(async id=>{
  if(Object.hasOwn(index.versions,id))return index.versions[id];
  const bytes=await window.crypto.subtle.digest('SHA-256',new TextEncoder().encode(id));
  return new Uint8Array(bytes)[2]%32
 }));
 const paths=[...new Set(parts)].map(i=>index.parts[i]);
 if(paths.some(x=>!x)||paths.length>14)return null;
 const rows=(await Promise.all(paths.map(p=>read(p)))).flat();
 const wanted=rows.filter(p=>familyIds(p).some(id=>keys.has(id)));
 const found=new Set(wanted.flatMap(familyIds));
 return [...keys].every(key=>found.has(key))?wanted:null
}
// A restrictive event query has a complete answer in those event files.
// Fall back to the full index on a mismatch, incomplete cache or prefix DOI.
// A shared, exact title can use the same verified blocks as a typed journal.
// Other subject/date constraints need the full result context for the picker.
const exactVenue=()=>tab==='library'&&journal&&!(search||method||year||term||shared)?D.titleKey(journal):'';
const subsetKey=()=>JSON.stringify([search,exactVenue()]);
async function journalSubset(plan,venue=''){
 const directory=await previewRequest;
 if(directory?.revision!==meta.revision||!directory?.bins||!directory?.titles)return null;
 const {paths,slots}=directory.bins;
 if(slots.length!==directory.titles.length)return null;
 compileSearch.addTitles(directory.titles.map(([name])=>name));
 const exact=venue?{ids:new Set([venue])}:compileSearch(plan.raw).parts.find(x=>x.journal)?.journal;
 if(!exact?.ids.size)return null;
 const chunks=new Set();
 let expected=0;
 directory.titles.forEach(([title,count],i)=>{
   if(exact.ids.has(D.titleKey(title))){
     expected+=count;chunks.add(paths[slots[i]])
   }
 });
 if(!expected||chunks.size>8||[...chunks].some(path=>!/^by-journal\/[a-f0-9]{15}\.json$/.test(path)))return null;
 const files=await Promise.all([...chunks].map(path=>read(path)));
 const selected=files.flat().filter(p=>exact.ids.has(D.journalKey(p)));
 if(selected.length!==expected||new Set(selected.map(p=>p.id)).size!==expected)return null;
 if(venue)previewData=directory;
 return selected
}
// null means use the full library. undefined means the index has no
// complete title, so the same input can still be a phrase or an event.
async function titleSubset(plan){
 if(!window.crypto?.subtle)return null;
 const bytes=await window.crypto.subtle.digest('SHA-256',new TextEncoder().encode(plan.title.key));
 const hash=Array.from(new Uint8Array(bytes),v=>v.toString(16).padStart(2,'0')).join('');
 const info=await read('bookmarks.json');
 const path=info.titles?.[hash.slice(0,2)];
 if(info.revision!==meta.revision||!/^by-title\/[a-f0-9]{15}\.json$/.test(path))return null;
 const bucket=await read(path);
 if(!bucket||typeof bucket!=='object'||Array.isArray(bucket)||!Object.keys(bucket).length)return null;
 const entries=bucket[hash.slice(2,20)];
 if(entries===undefined)return undefined;
 if(!Array.isArray(entries)||entries.some(i=>!Number.isInteger(i)))return null;
 const parts=[...new Set(entries)].map(i=>info.parts[i]);
 if(!parts.length||parts.length>8||parts.some(p=>!/^search\/[a-f0-9]{15}\.json$/.test(p)))return null;
 const hits=(await Promise.all(parts.map(p=>read(p)))).flat().filter(plan.sameTitle);
 return hits.length===entries.length&&new Set(hits.map(p=>p.id)).size===hits.length?hits:null
}
let limitedTo=null;
async function querySubset(q){
 if(ready||loading)return null;
 if(!q)return exactVenue()?journalSubset(null,exactVenue()):null;
 const plan=compileSearch(q);
 if(plan.title){
   const hits=await titleSubset(plan);
   if(hits!==undefined||plan.title.literal)return hits??null
 }
 if(plan.id){
   const rows=await byIdentifier(new Set([plan.id]));
   return rows?.length===1?rows:null
 }
 const ids=plan.candidates;
 if(!ids)return journalSubset(plan);
 const events=ids.map(id=>byId.get(id)).filter(e=>e?.n);
 if(events.length>10||events.reduce((n,e)=>n+e.n,0)>1800)return journalSubset(plan);
 if(!events.length)return [];
 const pages=await Promise.all(events.map(e=>loadPaperList(e.i)));
 if(pages.some((rows,i)=>rows.length!==events[i].n))return null;
 return [...new Map(pages.flat().map(p=>[p.id,p])).values()]
}
function paperLookup(rows){
 const index=new Map();
 for(const p of rows)for(const id of familyIds(p))index.set(id,p);
 return index
}
async function fullLibrary(){
 if(ready)return allRows;if(loading)return loading;
 fetchError=false;
 const revision=meta.revision;
 loading=(async()=>{
  try{
   async function fetchBlocks(retry=false){
   const parts=await read('manifest.json',retry);
   const blocks=[];let done=0,next=0;
   async function worker(){while(next<parts.length){
     const i=next++;blocks[i]=await read(parts[i]);done++;
     if($('#progress'))$('#progress').textContent=Math.round(done/parts.length*100)+'%';
   }}
   await Promise.all(Array.from({length:Math.min(5,parts.length)},worker));
   return blocks.flat();
   }
   const rows=await fetchBlocks().catch(()=>fetchBlocks(true));
   if(revision!==meta.revision)return [];
   allRows=reconcile(rows);paperMap=paperLookup(allRows);
   compileSearch.addTitles(new Set(allRows.filter(p=>p.kind==='article').map(p=>p.journal)));
   ready=true;return allRows
  }catch(e){if(revision===meta.revision){fetchError=true;loading=null}throw e}
 })();return loading
}
const journalURL=(code,evidence='')=>base('?tab=library&q='+enc(code.toUpperCase())+(evidence?'&evidence='+evidence:'')+(english?'&lang=en':''));
function quickSerials(){
 const journals=Object.entries(meta.priority||{});
 if(!journals.length)return '';
 return `<div class="serial-jump" aria-label="${t('重点期刊','Core journals')}">
 <span>${t('重点期刊','Journals')}</span>
 ${journals.map(([k,r])=>`<a href="${journalURL(k)}" title="${esc(r.journal)}"${[k,r.journal.toLowerCase()].includes(search.toLowerCase().trim())?' aria-current="true"':''}>${k.toUpperCase()} <b>${fmt(r.papers)}</b></a>`).join('')}
 </div>`
}
function archiveNote(){
 const v=meta.catalogues,observed=meta.observations;
 if(!v)return '';
 return `<div class="archive-note"><p><b>${t('机构目录匹配','Agency matches')}</b></p>
 <p><a href="${base('?tab=library&kind=data'+(english?'&lang=en':''))}">${t('按平台查数据、模型与代码','Browse research data and code')}</a> · ${fmt(meta.counts?.data||0)} ${t('条资料，含独立台站记录。','records including station deposits.')}</p>
 <p><a href="${base('?tab=library&kind=preprint'+(english?'&lang=en':''))}">${t('按平台查独立预印本','Standalone preprints by server')}</a> · ${fmt(meta.counts?.preprint||0)}　<a href="${base('?tab=library&kind=report'+(english?'&lang=en':''))}">${t('按机构查报告','Reports by agency')}</a> · ${fmt(meta.counts?.report||0)}</p>
 ${meta.warehouseAudit?`<p class="deposit-check">${linkOut(repo+'/blob/main/config/warehouse-audit.json',t('USGS 出版库核对','USGS publications audit'))} · ${meta.warehouseAudit.start}–${meta.warehouseAudit.through} · ${fmt(meta.warehouseAudit.unique)} ${t('个不同的候选编号，含未通过主题筛选的记录。','unique candidate IDs before topic selection.')}</p>`:''}
 ${meta.depositAudit?`<p class="deposit-check">${linkOut(repo+'/blob/main/config/deposit-audit.json',t('DataCite 历年核对','DataCite historical check'))} · ${meta.depositAudit.start}–${meta.depositAudit.through} · ${fmt(meta.depositAudit.records)} ${t('个候选 DOI，已逐页核对。包括待筛选和不同版本的资料。','candidate DOIs checked page by page, including separate versions and unselected records.')} ${t('登记截止','Registered through')} ${beijing(meta.depositAudit.cutoff).slice(0,16)} ${t('北京时间','UTC+8')}</p>`:''}
 ${observed?.series?`<p><a href="${base('?method=pmel'+(english?'&lang=en':''))}">NOAA PMEL · ${t('海啸专题','Tsunami reports')}</a> · ${fmt(Object.keys(observed.reports).length)} ${t('场','events')}　<a href="${base('?method=sea-series'+(english?'&lang=en':''))}">${t('DART 与沿岸验潮序列','DART and tide gauges')}</a> · ${observed.series.events} ${t('场','events')} · ${fmt(observed.series.count)} ${t('份文件','files')}</p>`:''}
 ${meta.products?.nglOffsets?`<p><a href="${base('?method=nglOffsets'+(english?'&lang=en':''))}">NGL · GNSS ${t('地震观测','earthquake observations')}</a> · ${fmt(meta.products.nglOffsets.events)} ${t('场地震','events')} · ${fmt(meta.products.nglOffsets.tables)} ${t('份位移表','offset tables')} · ${fmt(meta.products.nglOffsets.figures)} ${t('幅图','figures')}</p>`:''}
 ${meta.products?.nglOffsets?.review?.length?`<p>${t('NGL 待核对','NGL pending')} · ${meta.products.nglOffsets.review.map(key=>linkOut('https://geodesy.unr.edu/news_items/'+key,esc(key))).join(' · ')}</p>`:''}
 ${meta.products?.gsi?`<p><a href="${base('?method=gsi'+(english?'&lang=en':''))}">${t('日本国土地理院','Japan')} · GSI</a> · ${fmt(meta.products.gsi.events)} ${t('场地震','events')} · ${fmt(meta.products.gsi.sets)} ${t('套资料','releases')} · ${fmt(meta.products.gsi.dois)} DOI</p>`:''}
 ${meta.products?.aria?`<p><a href="${base('?method=aria'+(english?'&lang=en':''))}">NASA JPL · ARIA</a> · ${fmt(meta.products.aria.events)} ${t('场地震','events')} · ${fmt(meta.products.aria.files)} ${t('个数据文件','data files')} · <a href="${base('?method=nisar'+(english?'&lang=en':''))}">${fmt(meta.products.aria.nisar)} NISAR</a></p>`:''}
 ${['aria','gsi'].map(k=>{const q=meta.products?.[k]?.review;return !q?.length?'':`<p>${t('待核对震例','Awaiting association')} · ${q.length} · ${q.slice(0,10).map(code=>linkOut(k==='aria'?'https://aria-share.jpl.nasa.gov/'+code:'https://research-opendata.gsi.go.jp/tech_data/'+code+'/'+code+'-lp.html',esc(code))).join(' · ')}</p>`}).join('')}
 ${meta.products?.coseis?`<p><a href="${base('?method=coseis'+(english?'&lang=en':''))}">JPL · COSEIS</a> · ${fmt(meta.products.coseis.events)} ${t('场地震','events')} · ${fmt(meta.products.coseis.radar)} ${t('份雷达产品','radar products')} · <a href="${base('?method=s2'+(english?'&lang=en':''))}">${fmt(meta.products.coseis.optical)} ${t('份光学产品','optical products')}</a></p>`:''}
 ${meta.products?.esm?`<p><a href="${base('?method=esm'+(english?'&lang=en':''))}">ESM · ${t('强震动台站','Strong-motion stations')}</a> · ${fmt(meta.products.esm.matched)} ${t('场地震','events')} · ${fmt(meta.products.esm.stations)} ${t('个震例与台站组合','event–station pairs')}</p>`:''}
 ${meta.products?.nied&&meta.products?.nzSlip?`<p><a href="${base('?method=nied'+(english?'&lang=en':''))}">NIED · ${t('日本强震波形反演','Japan · Strong-motion inversions')}</a> ${fmt(meta.products.nied.matched)} ${t('份','reports')} · <a href="${base('?method=nz-slip'+(english?'&lang=en':''))}">GeoNet · ${t('新西兰断层滑动模型','New Zealand · Fault slip')}</a> ${fmt(meta.products.nzSlip.matched)} ${t('套','models')}</p>`:''}
 <p>GFZ GEOFON ${fmt(v.gfz)} · Global CMT ${fmt(v.gcmt)} · GEOSCOPE ${fmt(v.geoscope||0)} · ISC ${fmt(v.isc)} ${t('个震例。以上资料独立于论文统计。','events. These records are separate from publication totals.')}</p>
 ${v.samples?`<p><a href="${base('?method=geoscope'+(english?'&lang=en':''))}">GEOSCOPE · ${t('查带波形包的震例','Earthquakes with waveform files')}</a> · ${fmt(v.samples)} ${t('场，按机构页面列出的附件统计。','events with archive links listed by IPGP.')}</p>`:''}
 ${meta.products?`<p>${linkOut('https://earthquake.usgs.gov/data/finitefault/','USGS')} · ${fmt(meta.products.models.matched)} ${t('个震例','events')} · ${fmt(meta.products.solutions)} ${t('套有限断层模型','finite-fault models')} · ${fmt(meta.products.archives)} ${t('个旧版资料包','legacy archives')} · ${fmt(meta.products.curves)} ${t('条矩率曲线','moment-rate curves')}</p>
 <p>${linkOut('https://comet.nerc.ac.uk/earthquakes/COMET_EIDP.html','COMET · LiCSAR')} · ${fmt(meta.products.comet.matched)} ${t('个震例匹配雷达响应页面。','events matched to InSAR response pages.')} ${linkOut('https://doi.org/10.3390/rs12152430','Lazecký et al. (2020)')}</p>`:''}
 ${observed?`<p>${linkOut('https://geodesy.unr.edu/','NGL')} · ${fmt(observed.ngl.count)} ${t('个 GNSS 站，最终日解至','GNSS sites · final daily through')} ${observed.ngl.final.through} · ${t('5 分钟快速解至','rapid 5 min through')} ${observed.ngl.five.through}</p>
 <p>${linkOut('https://doi.org/10.7289/V5PN93H7','NOAA NCEI')} · ${fmt(observed.water.events)} ${t('个震例，','events · ')}${fmt(observed.water.count)} ${t('条海啸观测。要求海啸与地震两个编号、发震日期相符。','tsunami observations. Both agency IDs and the earthquake date must agree.')}</p>`:''}
 <p>${t('点击震例中的观测查询按钮，才会向 EarthScope 或 Copernicus 发送该震例的时间和震中坐标。','Only a station or radar query sends this event’s time and coordinates to EarthScope or Copernicus.')}</p>
 <p>${linkOut('https://doi.org/10.31905/EJ3B5LV6','International Seismological Centre (2026), On-line Event Bibliography')} · ${linkOut('https://doi.org/10.1785/0220130143','Di Giacomo et al. (2014)')} · ${linkOut('https://doi.org/10.1785/0220200415','GEOFON · Quinteros et al. (2021)')} · ${linkOut('https://www.globalcmt.org/','Global CMT Project')}</p></div>`
}
function journalChecks(){
 const audit=meta.journalAudit,feed=meta.sources?.venues?.priority;
 if(!audit||!meta.priority)return '';
 const date=v=>v?beijing(v):t('暂无记录','No check yet');
 const badge=feed?.status==='ok'?t('本轮已核对','Complete'):feed?.attempted?t('本轮未完成','Incomplete'):t('等待检查','Pending');
 const cell=(k,v,link)=>`<a href="${journalURL(k,link)}" aria-label="${k.toUpperCase()} · ${link==='linked'?t('关联震例','Linked'):link?t('专题研究','Subject studies'):t('全部收录','All')} · ${fmt(v)}">${fmt(v)}</a>`;
 const inventory=Object.values(audit.counts).reduce((n,v)=>n+v,0);
 return `<section class="serial-audit">
 <div class="serial-caption"><h3>${t('重点期刊','Core journals')}</h3>
 <span class="${feed?.status==='ok'?'s-ok':'s-warn'}">${badge}</span></div>
 <div class="serial-audit-row serial-audit-head"><span>${t('期刊','Journal')}</span><span>${t('已收录','Indexed')}</span><span>${t('关联震例','Linked')}</span><span>${t('专题研究','Studies')}</span><span>RSS</span></div>
 ${Object.entries(meta.priority).map(([k,r])=>`<div class="serial-audit-row">
 <a href="${journalURL(k)}" title="${esc(r.journal)}" class="serial-name">${k.toUpperCase()}</a>
 ${cell(k,r.papers,'')}${cell(k,r.linked,'linked')}${cell(k,r.papers-r.linked,'subject')}
 <a href="${base('journals/'+k+'.xml')}" aria-label="${k.toUpperCase()} RSS" title="${k.toUpperCase()} RSS" target="_blank" rel="noopener">${ic('rss',15)}</a>
 </div>`).join('')}
 <p>${t('上次完整核对新登记题录','Last complete check of new registrations')} · ${date(feed?.checked)}</p>
 <details><summary>${t('目录核对范围','Inventory coverage')} · ${audit.from}–${audit.through}</summary>
 <p>${t('按两种 ISSN 逐年核对 Crossref 的全部期刊文章。','Annual Crossref checks by both ISSNs.')} ${Object.entries(audit.counts).map(([k,n])=>k.toUpperCase()+' '+fmt(n)).join(' / ')}${t('，共 ',' · ')}${fmt(inventory)} ${t('个 DOI，含所有学科。','DOIs across all disciplines.')}</p>
 <p>${t('目录核对完成于','Inventory completed')} ${date(audit.at)}。${t('上表只计通过地学筛选的研究。索引延迟和缺少摘要仍可能导致遗漏。','The table counts selected Earth science studies only. Indexing delays and missing abstracts can leave gaps.')}</p>
 ${feed?.checked?`<p>${t('最近完整登记窗口','Latest complete window')} · ${esc(feed.since)} – ${esc(feed.through)} (UTC)<br>${Object.entries(feed.venues||{}).map(([k,n])=>esc(k.toUpperCase())+' '+fmt(n)).join(' / ')} ${t('条可读题录，含重复核对。','readable records, including repeat checks.')}</p>`:''}
 ${feed?.changes?.checked?`<p>${t('上次核对修订','Revisions checked')} · ${date(feed.changes.checked)}</p>`:''}
 ${linkOut(repo+'/blob/main/config/journal-audit.json',t('逐年核对表','Annual counts')+ic('upRight',12),'more')}
 </details></section>`
}
function journalCoverage(){
 const c=meta.catalogueAudit;
 if(!c)return '';
 return `<details id="coverage" class="coverage"${location.hash==='#coverage'?' open':''}>
 <summary>${t('逐刊核对','Journal coverage')} <span>${c.titles} ${t('份来源目录','serial catalogues')} · ${c.start}–${c.through}</span></summary>
 <div class="coverage-body"><p role="status">${t('正在加载核对表…','Loading inventory…')}</p></div></details>`
}
function yearIntervals(numbers){
 const spans=[];
 for(const n of numbers){const last=spans.at(-1);if(last&&last[1]+1===n)last[1]=n;else spans.push([n,n])}
 return spans.map(([a,b])=>a===b?a:a+'–'+b).join(' · ')
}
async function loadCoverage(box){
 const node=$('.coverage-body',box);
 if(!node||node.dataset.state)return;
 node.dataset.state='fetching';
 try{
  const c=await read(meta.catalogueAudit.path);
  if(!node.isConnected)return;
  const size=c.through-c.start+1;
  const filters=[['',t('全部来源','All sources')],['monitored',t('定时逐刊检查','Scheduled journals')],['series',t('会议与简报','Proceedings & reports')],['pending',t('有年份待查','Years pending')],['empty',t('目录未返回','No directory records')],['missing',t('有题名待补','Missing titles')],['noStudies',t('站内未收录','No studies indexed')]];
  const short=name=>D.acronyms.get(D.titleKey(name))||'';
  const url=name=>base('?tab=library&'+(c.series?.[name]?'kind='+c.series[name]+'&repo=':'kind=article&journal=')+enc(name)+(english?'&lang=en':''));
  const rows=c.rows.map(([name,ids,years,cr,oa,missing,editions,extra])=>{
   const group=c.series?.[name],issues=new Set(group?['series']:[]);
   if(c.monitored?.includes(ids[0]))issues.add('monitored');
   if(years.length<size)issues.add('pending');
   if(!cr&&!oa&&(years.length||extra.length))issues.add('empty');
   if(missing)issues.add('missing');
   if(!editions.length)issues.add('noStudies');
   const abbr=short(name);
   const direct=({'地震研究':'dzyj','大地测量与地球动力学':'castdd','Journal of Geodesy and Geoinformation Science':'jggs','测绘学报':'castch','地球物理学进展':'castpg','地震工程学报':'hep','世界地震工程':'wee','地震地质':'dd','地震':'dz','内陆地震':'nldz','中国地震':'zg','武汉大学学报（信息科学版）':'whu'})[name];
   const recent=meta.sources?.[direct], receipt=c.publisherIssues?.[direct];
   const terms=[abbr,name,...ids,...editions.map(([v])=>v)];
   const dates=yearIntervals(years)||t('待查','Pending');
   const total=editions.reduce((sum,[,v])=>sum+v,0);
   const source=(sourceName,n,windows)=>`<span>${sourceName} <b>${windows.length?fmt(n):'—'}</b></span>`;
   const anchor=(label,n,compact)=>`<a href="${url(label)}" aria-label="${esc(label)} · ${n}">${compact?'':esc(label)+' · '}${fmt(n)} ${ic('upRight',12)}</a>`;
   return {issues,abbr,terms,html:`<li>
    <div class="coverage-label"><strong>${esc(name)}</strong>${issues.has('monitored')?'<small>'+t('重点监测','Monitored')+'</small>':''}${group?'<small>'+kind(group)+'</small>':''}${abbr?`<small>${esc(abbr)}</small>`:''}</div>
    <span class="coverage-count">${t('站内','Indexed')} ${editions.length===1?anchor(editions[0][0],total,true):fmt(total)}</span>
    <div class="coverage-id">ISSN ${ids.map(esc).join(' / ')}</div>
    <div class="coverage-detail">${source('Crossref',cr,years)}<span>${dates}</span></div>
    ${extra.length?`<div class="coverage-detail">${source('OpenAlex',oa,extra)}<span>${yearIntervals(extra)}</span></div>`:''}
    ${name==='地震研究'&&c.dzyj?`<div class="coverage-detail">${linkOut(repo+'/blob/main/config/dzyj-issues.json',t('原刊目录','Journal archive')+' '+fmt(c.dzyj.records)+ic('upRight',11))}<span>${c.dzyj.issues} ${t('期','issues')} · ${c.dzyj.start}–${c.dzyj.finish}</span></div>`:''}
    ${receipt?`<div class="coverage-detail">${linkOut(repo+'/blob/main/config/publisher-issues.json',t('已核原刊','Publisher audit')+' '+fmt(receipt.records)+ic('upRight',11))}<span>${yearIntervals(receipt.years)} · ${receipt.issues} ${t('期','issues')}</span></div>`:''}
    ${recent?`<div class="coverage-detail">${linkOut(recent.url,t('期刊直查','Publisher')+ic('upRight',11))}<span>${recent.checked?beijing(recent.checked).slice(0,10)+' · ':''}${recent.status==='ok'?t('已返回','Checked'):recent.status?t('未完成','Incomplete'):t('待查','Pending')}</span></div>`:''}
    ${issues.has('empty')?`<div class="coverage-flag">${t('索引未返回题录，站内另计其他来源。','No index results. Other sources may contribute records.')}</div>`:''}
    ${missing?`<div class="coverage-flag">${missing} ${t('条缺题名','missing titles')}</div>`:''}
    ${editions.length>1?`<div class="coverage-editions">${editions.map(([k,n])=>anchor(k,n,false)).join(' ')}</div>`:''}
    </li>`}
  });
  node.innerHTML=`<p>${c.monitored?t('定时检查 '+c.monitored.length+' 种重点期刊的新登记与修订。其他来源保留历史记录，仍可通过主题和震例检索补充。','Scheduled ISSN checks cover '+c.monitored.length+' journals. Other publications remain searchable and can be added by topic or earthquake.') :''}</p><p>${t('按 ISSN 逐年查 Crossref，部分期刊另查 OpenAlex。列出的年份有完整分页回执。目录含所有学科，两库有重叠，请勿相加。','Crossref is checked by ISSN and year, with a second check in OpenAlex for selected journals. Only years with reconciled page counts are shown. Counts include other fields and overlap across sources.')}</p>
  <p>${t('站内仅计筛选后的相关成果。会议资料和研究简报单列，点击数量可查看清单。','Indexed counts include relevant studies from all sources. Proceedings and research reports are listed separately. Select a count to view the records.')} ${t('核对截至','Inventory as of')} ${beijing(c.asOf).slice(0,10)} · ${linkOut(repo+'/blob/main/config/catalogue-audit.json',t('逐年底表','Annual data')+ic('upRight',12))}</p>
  <div class="coverage-tools"><input type="search" placeholder="${t('刊名、缩写或 ISSN','Journal, acronym or ISSN')}" aria-label="${t('搜索核对表','Search journal coverage')}">
  <select aria-label="${t('核对范围','Coverage filter')}">${filters.map(([k,s])=>`<option value="${k}">${s} (${rows.filter(r=>!k||r.issues.has(k)).length})</option>`).join('')}</select></div>
  <div class="coverage-results" role="status"></div><ul class="coverage-list" tabindex="0" aria-label="${t('期刊核对结果','Journal inventory')}"></ul>
  <p>${t('所有期刊合计 · 原缺题名','All journals · Missing titles at source')} ${fmt(c.missing)} · ${t('已补核','Resolved')} ${fmt(c.recovered)} · ${t('待核','Pending')} ${c.unresolved.length}</p>${c.unresolved.length?`<details><summary>${t('待核的 DOI','Unresolved DOIs')}</summary>${c.unresolved.map(k=>linkOut('https://doi.org/'+k,esc(k))).join(' · ')}</details>`:''}
  <p>${t('另有','A further')} ${fmt(c.unassigned)} ${t('条记录的刊名或分刊归属不确定，暂不计入分刊数。','records with ambiguous journal names or series were left unassigned.')}</p>`;
  const input=$('input',node),select=$('select',node),list=$('ul',node);
  const norm=value=>value.toLowerCase().replace(/[\s‐‑–:-]+/g,'');
  function draw(){
   const q=norm(input.value.replace(/^(?:(?:e|p|print|online)[ -]*)?issn[\s:：-]*/i,''));
   const exact=rows.filter(r=>q&&r.terms.some(s=>norm(s)===q));
   const found=(exact.length?exact:rows.filter(r=>r.terms.some(s=>norm(s).includes(q)))).filter(r=>!select.value||r.issues.has(select.value));
   $('.coverage-results',node).textContent=found.length?found.length+' '+t('份来源目录','serial catalogues'):t('未找到期刊，请更换关键词或筛选条件。','No matching journals. Change the search or filter.');
   list.innerHTML=found.map(r=>r.html).join('');
   list.hidden=!found.length;list.scrollTop=0
  }
  input.addEventListener('input',draw);select.addEventListener('change',draw);draw();
  node.dataset.state='ready'
 }catch{
  delete node.dataset.state;
  node.textContent=t('核对表加载失败。收起再打开可重试。','Unable to load the inventory. Close and reopen it to try again.')
 }
}
document.addEventListener('toggle',e=>{if(e.target.id==='coverage'&&e.target.open)loadCoverage(e.target)},true);
function jumpCoverage(){
 const box=$('#coverage');
 if(box){box.open=true;loadCoverage(box);box.scrollIntoView()}
}
function libHeader(shelf){
 return `<section class="sublead"><div class="wrap"><div class="libtop ${shelf?'shelf-intro':''}"><div><div class="eyebrow">${ic(shelf?'bookmark':'book',24)}</div>
 <h1>${shelf?t('我的关注','Following'):t('文献检索','Search research')}</h1>
 <p>${shelf?t('书签留在当前浏览器。论文与预印本有变动时会标记，可在震例页确认已看。','Saved here in your browser. Review article and preprint changes on the event page.'):t('支持题名、作者、方法、刊名、ISSN 或 DOI。相关版本合并显示。','Search by title, author, method, journal, ISSN or DOI. Related versions are grouped.')}</p></div>
 ${shelf?`<div class="action-group"><button class="line" data-act="export">${ic('down')} ${t('导出关注','Export')}</button><button data-act="import" class="line">${t('导入','Import')}</button><input type="file" id="import" hidden accept=".json"></div>`:`<div class="action-group"><button data-act="rss" class="line">${ic('rss')} ${t('订阅主题','Topic RSS')}</button></div>`}</div>
 ${searchBox(t('堪察加 SWOT、反投影、DOI…','Try Kamchatka SWOT, back-projection or a DOI'))}${shelf?'':`<div id="journal-shortcuts">${quickSerials()}</div>`}</div></section>
 <div class="wrap papers-layout"><div id="side"></div><section class="paper-main" id="catalog">
 <h2 class="sr-only">${t('检索结果','Search results')}</h2>
 <div id="edits"></div><div id="results" aria-live="polite"></div></section></div>`;
}
const allKinds=['article','preprint','conference','data','report'];
function sideFilters(rows){
 if($('#journal-shortcuts'))$('#journal-shortcuts').innerHTML=quickSerials();
 const sub=tab==='shelf';
 const scoped=sub||(ready&&!!(search||year||term||method||shared||linkType));
 const count=k=>scoped?rows.filter(p=>p.kind===k).length:meta.counts[k]||0;
 const bounds=allKinds.map(k=>[k,kind(k),count(k)]).filter(a=>a[2]||a[0]===category);
 if(category==='research')bounds.unshift(['research',t('论文与预印本','Papers & preprints'),count('article')+count('preprint')]);
 $('#side').innerHTML=(sub?`<h2>${t('我的书架','My library')}</h2>${tabstrip([['list',t('关注震例','Events'),saves.size],['updates',t('震例动态','Updates')],['saved',t('收藏文献','Saved works'),savedPapers.size]],'mode',mode,'sidebuttons')}`:'')
 +(!sub||mode!=='list'?`<h2>${t('文献类型','Record type')}</h2>${tabstrip([['',t('全部类型','All records'),scoped?rows.length:meta.records],...bounds],'kind',category,'sidebuttons')}`:'')
 +(sub&&saves.size?`<button class="opml-link" data-act="recent-feeds">${ic('rss',15)} ${t('新发表 · 近 30 天','New · past 30 days')}</button><button class="opml-link" data-act="opml">${ic('rss',15)} ${t('全部资料 · 含简报','All records and reports')}</button><button class="opml-link" data-act="paper-feeds">${ic('rss',15)} ${t('论文与预印本 · 含补录','Papers incl. backfills')}</button><p class="caption">${t('导出 OPML，在 NetNewsWire 导入','Export OPML for NetNewsWire')}</p>`:'')
 +(!sub?`<a href="${base('?tab=library#journals')}" data-act="journals" aria-haspopup="dialog" class="browse-journals">${ic('journals',18)}${t('浏览期刊','Browse journals')}${ic('next',15)}</a>`:'')
 +`<a href="${base(paths.about)}" class="methodlink">${ic('info',16)} ${t('日期与版本说明','Dates and versions')}</a>`;
}
const canPreviewTitles=()=>previewData&&!search&&!method&&!term&&!year;
function showPreview(){
 if(ready||fetchError||tab!=='library')return;
 sideFilters([]);
 const offer=canPreviewTitles()&&['','article','research'].includes(category);
 const preview=offer&&!(journal||jcr||cas||sort)&&pageNo===1;
 const status=$('#progress')?.textContent||'0%';
 $('#edits').innerHTML=`<div class="index-progress" role="status">${ic('papers',17)}
   <span>${preview?t('最新发表','Latest publications'):t('检索结果','Results')}</span>
   <span class="index-meter">${t('索引','Index')} <strong id="progress">${status}</strong></span>
   ${offer?`<button type="button" class="pick-journal" aria-haspopup="dialog" data-act="journals">${ic('journals',15)}${t('期刊','Journals')}${ic('chevron',13)}</button>`:''}</div>`;
 $('#results').innerHTML=preview?paperRows(previewData.rows).slice(0,12).map(pcard).join(''):'';
}
async function library(shelf){
 const generation=++loadSequence;shelfRows=null;
 if(shelf)scope='all';
 $('#main').innerHTML=libHeader(shelf);sideFilters([]);
 if(shelf&&mode==='list'){renderShelf();return}
 if(ready){refresh();return}
 if(!shelf){
   showPreview();
   const preview=previewRequest.then(v=>{
     if(v?.revision!==meta.revision||!Array.isArray(v.rows)||!Array.isArray(v.titles)||ready||generation!==loadSequence||fetchError)return;
     previewData=v;compileSearch.addTitles(v.titles.map(([name])=>name));showPreview();
     if(location.hash==='#journals'&&canPreviewTitles()&&!query.get('paper')&&!modal.open){
       document.title=t('期刊目录','Journal directory')+' · QuakeAtlas';
       openJournals();
       if(modal.open)return new Promise(done=>modal.addEventListener('close',done,{once:true}));
     }
   });
   // A direct visit to the picker needs only the title counts until a choice
   // is made. Esc or a broad selection resumes the normal full search.
   if(location.hash==='#journals'&&!search&&!query.get('paper')){
     await preview;
     if(generation!==loadSequence)return;
     if(!modal.open)updateLinks()
   }
 }else $('#edits').innerHTML=`<div class="index-progress" role="status">${ic('bookmark',16)}
    ${mode==='saved'?t('收藏文献','Saved works'):t('震例动态','Updates')}<span class="index-meter">${t('正在整理','Preparing…')}</span></div>`;
 return loadView(shelf,generation)
}
async function loadView(shelf,generation){
 const key=subsetKey();
 try{
  const rows=await (shelf?shelfSubset(mode):querySubset(search)).catch(()=>null);
  if(generation!==loadSequence)return;
  if(rows&&!ready){
   if(shelf)shelfRows=reconcile(rows);
   else{
    if(key!==subsetKey())return loadView(false,generation);
    limitedTo=key;allRows=reconcile(rows);ready=true
   }
   paperMap=paperLookup(shelf?shelfRows:allRows)
  }else await fullLibrary();
  if(generation===loadSequence)refresh()
 }
 catch(e){if(generation!==loadSequence)return;$('#edits').replaceChildren();$('#results').innerHTML=blank(t('文献索引没有完整载入','Incomplete index'),t('请检查网络再试。','Please check your connection.'))+`<button class="line" data-act="retry">${t('重试','Retry')}</button>`}
}
function renderShelf(){
 sideFilters([]);
 if(!saves.size){$('#edits').innerHTML='';$('#results').innerHTML=blank(t('还没有关注震例','Follow an event'),t('在震例旁点击书签，即可集中查看这些地震新发表的研究。','Use the bookmark beside an event to follow its literature.'))+`<a href="${base()}" class="line">${t('浏览震例','Browse events')} ${ic('arrow')}</a>`}
 else renderEventDirectory();
}
const isIndexOnly=p=>p.id.startsWith('oa-')&&p.url?.startsWith('https://openalex.org/');
function metaLink(p){
 const doi=p.id.startsWith('10.');
 return linkOut(ext(p),`${doi?'<strong>DOI</strong> '+esc(p.id):isIndexOnly(p)?t('OpenAlex 题录','OpenAlex record'):/^(?:zgdz|dzyj|chxb|ddcn|dzcn|oa)-/.test(p.id)?t('期刊原文','Journal record'):t('机构原文','Institutional source')} ${ic('upRight',13)}`,'doi')
}
const observations=window.QuakeObservations.create({t,ic,esc,linkOut,eventURL});
const inventoryView=window.QuakeInventory.create({t,ic,esc,fmt,linkOut,read,showDialog,download,abbr,distance:window.QuakeObservations.distance});
const imaging=window.QuakeImaging({t,ic,esc,download,linkOut,eventURL,abbr,base});
const samplePaper=p=>['10.1029/2023jb027260','10.5281/zenodo.10495468'].includes(p.id);
const linkLabels=()=>({
 sample:t('多震例样本','Catalogue sample'),context:t('余震对照','Aftershock context'),
 title:t('题名关联','Title match'),named:t('按震名匹配','Event name only'),abstract:t('摘要关联','Abstract match'),sequence:t('双震序列','Doublet'),
 isc:t('ISC 书目核对','ISC cross-check'),verified:t('震例核对','Verified match'),versions:t('版本关联','Linked version')
});
function evidenceType(p){
 if(!active)return p.events.length?'linked':'subject';
 const proof=p.proof?.[p.events.indexOf(active)]||'';
 if(proof.startsWith('ISC 书目'))return 'isc';
 if(proof.startsWith('多震例')||proof.startsWith('补充表')||proof.startsWith('表 ')||proof.startsWith('子震源参数表'))return 'sample';
 if(proof.includes('余震机制'))return 'context';
 if(proof==='标题地名')return 'named';
 if(proof.startsWith('标题'))return 'title';
 if(proof.startsWith('摘要'))return 'abstract';
 if(proof.startsWith('双震'))return 'sequence';
 if(proof.startsWith('版本'))return 'versions';
 return proof?'verified':'';
}
function evidenceHint(p){
 if(!active)return '';
 const role=evidenceType(p);
 if(role==='sample'&&p.events.length>6)return '';
 if(!['named','abstract','sequence','versions','sample','context','isc'].includes(role))return '';
 return `<button class="match-tag" data-act="paper" data-key="${esc(p.id)}" title="${t('查看关联依据','View match evidence')}">${ic('info',12)} ${linkLabels()[role]}</button>`
}
function pcard(p){
 const key=esc(p.id),title=pTitle(p),other=title===p.title?p.translation:p.title;
 const auth=p.authors.join(english?', ':' · ');
 const evs=p.events.map(i=>byId.get(i)).filter(e=>e&&iSafe(e)&&e.i!==active);
 return `<article class="paper">
  <div class="p-line">${badge(p.kind)}${journals.venue(p)}
  <time title="${sourceLabel(p.basis)}">${sort==='added'?t('收录更新 ','Indexed ')+p.changed+' · ':''}${['registered','seen'].includes(p.basis)||sort==='added'?sourceLabel(p.basis)+' ':''}${p.date}</time>${star(p.id,true)}</div>
  <h3><a href="${eventURL(active||p.events[0],p.id)}" data-act="paper" data-key="${key}">${esc(title)}</a></h3>
  ${other?`<p class="p-original" lang="${enZh(other)?'zh-CN':'en'}">${esc(other)}</p>`:''}
  ${auth?`<p class="authors">${esc(short(auth,158))}${auth.length>158?` <button data-act="paper" data-key="${key}">${t('全部作者','All authors')} (${p.authorCount||p.authors.length})</button>`:''}</p>`:''}
  <div class="p-tags">${!p.events.length?`<span class="subject-label">${ic('book',13)} ${t('专题研究','Subject study')}</span>`:samplePaper(p)?`<a href="${active&&current?.imaging?eventURL(active)+'#imaging':base('?scope=all&method=bp-figure')}">${t('56 场反投影图解','56 BP plots')}</a>`:p.events.length>6?`<button class="match-tag" data-act="paper" data-key="${key}">${ic('info',12)} ${(p.proof?.some(v=>v.startsWith('表 '))?t('多震例样本 · '+p.events.length+' 场',p.events.length+' samples'):t('涉及 '+p.events.length+' 场地震',p.events.length+' events'))}</button>`:evs.slice(0,3).map(e=>`<a href="${eventURL(e.i)}">${esc(label(e))} · ${e.d.slice(0,4)}</a>`).join('')}${chips(p.tags,4)}${evidenceHint(p)}</div>
  <div class="p-foot">${metaLink(p)}<button data-act="paper" data-key="${key}" class="open-paper">${p.zh?t('阅读导读','Read summary'):t('题录详情','Details')} ${ic('arrow',15)}</button></div>
 </article>`;
}
function iSafe(e){return Number.isInteger(e.i)}

const primaryTopics=new Set(['source','tsunami','geodesy','bp','multi','swot','waveform','rupture','aftershock']);
const scholarship=p=>p.kind==='article'||p.kind==='preprint';
const paperDated=p=>!['registered','seen'].includes(p.basis);
function relatedCounts(items){
 const count=new Map();
 for(const p of items)for(const n of new Set(p.events))if(n!==active&&byId.has(n))count.set(n,(count.get(n)||0)+1);
 return [...count.entries()].sort(([a,x],[b,y])=>y-x||b-a)
}
function commonChoice(p){
 if(!shared)return true;
 const others=p.events.filter(n=>n!==active);
 return shared==='only'?!others.length:shared==='any'?!!others.length:others.includes(+shared)
}
function commonLabel(i){
 const e=byId.get(Number(i));
 return e?e.d+' · '+label(e):abbr(i)
}
function commonBlock(items){
 const specific=items.filter(p=>p.events.length<=6);
 const priority=new Map(relatedCounts(specific));
 const common=relatedCounts(items).sort(([a],[b])=>(priority.get(b)||0)-(priority.get(a)||0)).slice(0,6);
 if(!common.length)return '';
 return `<section class="analysis-block"><h3>${t('与其他震例共同收录','Papers also indexed under')}</h3>
 <p class="caption">${t('优先列出共同研究的震例。数字包含大样本论文，每篇在全站只计一次。','Pairs from focused studies appear first. Counts include large samples. Each work is counted once sitewide.')}</p>
 <div class="intersections together">${common.map(([i,n])=>`<button data-act="breakout" data-shared="${i}"><span>${esc(label(byId.get(i)))}<small>${byId.get(i).d} · ${abbr(i)}</small></span><b>${!priority.has(i)?`<small>${t('仅多震例','Large samples only')}</small>`:''}${fmt(n)}</b>${ic('next',13)}</button>`).join('')}</div></section>`
}
function overview(){
 const items=evPapers.filter(scholarship),dated=items.filter(paperDated);
 const years=new Map(),stats=new Map();
 for(const x of dated){
   const yr=x.date.slice(0,4);
   if(!years.has(yr))years.set(yr,[0,0]);
   years.get(yr)[Number(x.kind==='preprint')]++;
 }
 for(const x of items)for(const name of x.terms||[])stats.set(name,(stats.get(name)||0)+1);
 const yearly=[...years.entries()].sort(([a],[b])=>b.localeCompare(a));
 const max=Math.max(1,...yearly.map(([,c])=>c[0]+c[1]));
 const width=n=>(100*n/max).toFixed(2)+'%';
 const labels=[t('期刊论文','Journal'),t('独立预印本','Preprint')];
 const bars=yearly.map(([yr,[a,b]])=>`<button data-act="breakout" data-year="${yr}" title="${yr} · ${labels[0]} ${a} · ${labels[1]} ${b}">
     <span>${yr}</span><span class="bar-track" aria-hidden="true"><i style="width:${width(a)}"></i><i style="width:${width(b)}"></i></span>
     <b>${fmt(a)}<span class="sr-only"> ${labels[0]}</span></b><b>${fmt(b)}<span class="sr-only"> ${labels[1]}</span></b>${ic('next',13)}</button>`).join('');
 const frequent=[...stats.entries()].filter(([,n])=>n).sort(([x,a],[y,b])=>b-a||x.localeCompare(y)).slice(0,10);
 const combos=[['source','InSAR'],['source','GNSS'],['source','GPS'],['source','Joint inversion'],['tsunami','SWOT'],['tsunami','DART'],['tsunami','Tide gauge'],['rupture','Back-projection'],['aftershock','HypoDD']];
 const cross=combos.map(([topic,name])=>[topic,name,items.filter(x=>x.tags.includes(topic)&&x.terms?.includes(name)).length]).filter(v=>v[2]).sort((a,b)=>b[2]-a[2]).slice(0,6);
 const rest=items.length-dated.length;
 showDialog(`<p class="eyebrow">${abbr(current.i)} · ${current.u.slice(0,4)} </p>
 <h2 id="dialog-title">${esc(label(current))} · ${t('研究概览','Research overview')}</h2>
 <p class="dialog-intro">${t('期刊论文与独立预印本共','Journal articles and standalone preprints')} ${fmt(items.length)}${t(' 篇。同一研究有多个版本时，优先计期刊版。','. Each version family counts once.')}</p>
 ${yearly.length?`<section class="annual"><header><h3>${t('按发表年','By year')}</h3><span><i></i>${labels[0]}</span><span><i></i>${labels[1]}</span></header>
 <div class="year-bars">${bars}</div></section>`:''}
 ${rest?`<p class="caption">${rest} ${t('篇仅有登记或发现日期，未计入年度分布。','records without a publication date are omitted from the year chart.')}</p>`:''}
 ${cross.length?`<section class="analysis-block"><h3>${t('交叉检索','Combined searches')}</h3><div class="intersections">${cross.map(([topic,name,n])=>`<button data-act="breakout" data-topic="${topic}" data-term="${esc(name)}"><span>${esc(topics[topic])} <em>+</em> ${esc(name)}</span><b>${n}</b>${ic('next',13)}</button>`).join('')}</div></section>`:''}
 ${commonBlock(items)}
 ${frequent.length?`<section class="analysis-block"><h3>${t('观测与方法','Data and techniques')}</h3><div class="method-counts">${frequent.map(([name,n])=>`<button data-act="breakout" data-term="${esc(name)}">${esc(name)}<b>${fmt(n)}</b></button>`).join('')}</div></section>`:''}
 <p class="caption study-hint">${t('点击年份或方法可查看对应论文。方法来自题名或摘要，同一篇可命中多项。具体采用了哪些数据，请查原文。','Select a year or a technique to see the papers. A paper may appear under multiple terms. Check the original methods for actual use.')}</p>
 <div class="analysis-bottom"><button class="line" data-act="studyLink">${ic('copy',15)} ${t('复制概览链接','Copy overview link')}</button><button class="primary-button" data-act="breakout">${t('查看论文与预印本','Browse papers')} ${ic('arrow',15)}</button></div>`,'study-modal')
}
function breakout(node){
 reset();category='research';year=node.dataset.year||'';
 term=node.dataset.term||'';method=node.dataset.topic||'';shared=node.dataset.shared||'';filtersOpen=!!(year||term||method||shared);
 $('#modal').close();
 refresh();scrollToList();
}


function publicationWindow(){
 if(!['last7','last30','last90'].includes(year))return null;
 const days=Number(year.slice(4));
 const last=beijing(meta.at||Date.now()).slice(0,10);
 return [dateTime(Date.parse(last)-(days-1)*86400000).slice(0,10),last]
}
function withinPeriod(p,period){
 if(period)return paperDated(p)&&p.date.length===10&&p.date>=period[0]&&p.date<=period[1];
 return !year||p.date.startsWith(year);
}
function exportSubscriptions(kind='opml'){
 const recent=kind==='recent-feeds',papersOnly=kind==='paper-feeds';
 const selected=atlas.filter(e=>saves.has(e.i));
 if(!selected.length){notify(t('请先关注一个震例','Follow an event first'));return}
 const outlines=selected.map(e=>{
   const title=esc(`${e.d}  ${label(e)}  ${e.mt} ${f1(e.m)} · ${abbr(e.i)}`);
   const link=eventURL(e.i);
   return `  <outline type="rss" text="${title}" title="${title}" xmlUrl="${esc(link+(recent?'recent.xml':papersOnly?'papers.xml':'feed.xml'))}" htmlUrl="${esc(link)}"/>`;
 });
 const xml=`<?xml version="1.0" encoding="UTF-8"?>
<opml version="2.0"><head><title>QuakeAtlas</title></head><body>
<outline text="QuakeAtlas" title="QuakeAtlas">
${outlines.join('\n')}
</outline></body></opml>`;
 download(recent?'QuakeAtlas-New.opml':papersOnly?'QuakeAtlas-Papers.opml':'QuakeAtlas.opml',xml,'text/x-opml+xml');
}
function openJournals(){
 const preview=tab==='library'&&(!ready||(limitedTo!==null&&!!exactVenue()));
 if(preview&&!canPreviewTitles()){notify(t('正在加载文献索引…','Loading the index…'));return}
 journals.chooser(preview?[]:paperRows(pickerRows,true),{journal,cas,jcr,titles:preview?previewData.titles:null},(name,ca,jc)=>{
   category='article';applyJournal(name,ca,jc)
 })
}
function applyJournal(name,casValue='',jcrValue=''){
 journal=name;cas=casValue;jcr=jcrValue;
 if(journal||cas||jcr){category='article';repository=''}
 pageNo=1;refresh();
 const target=$('#edits .active-journal button')||$('#edits .pick-journal');
 target?.focus({preventScroll:true});
 if($('#edits').getBoundingClientRect().top<0)$('#edits').scrollIntoView({block:'start'});
}
function paperRows(baseList,forPicker=false,forTypes=false,ignoreEvidence=false){
 const period=publicationWindow();
 const exact=D.titleKey(journal);
 const restrict=!!(journal||cas||jcr);
 const matches=search?compileSearch(search).forRows(baseList).matches:null;
 let l=baseList.filter(p=>(forTypes||forPicker||!archiveCategory(category)||!repository||archiveName(p)===repository)&&commonChoice(p)&&(ignoreEvidence||!linkType||evidenceType(p)===linkType)&&(!term||p.terms?.includes(term))&&(forTypes||(forPicker?p.kind==='article':(!category||(category==='research'?scholarship(p)&&(!year||paperDated(p)):p.kind===category))))
  &&(forTypes||forPicker||!restrict||(p.kind==='article'&&(!exact||D.journalKey(p)===exact)&&D.accepts(journals.data.get(D.journalKey(p)),cas,jcr)))&&(!method||(method==='core'?p.tags.slice(0,2).some(v=>primaryTopics.has(v)):p.tags.includes(method)))&&withinPeriod(p,period)&&(!matches||matches(p)));
 if(forPicker||forTypes)return l;
 if(D.journalSorts.has(sort))return D.sortPapers(l,sort,journals.data);
 if(sort==='old')l.sort((a,b)=>a.date.localeCompare(b.date));
 else if(sort==='added')l.sort((a,b)=>b.changed.localeCompare(a.changed)||(b.changedAt||'').localeCompare(a.changedAt||'')||b.date.localeCompare(a.date));
 else if(sort==='notes')l.sort((a,b)=>Number(!!b.zh)-Number(!!a.zh)||b.date.localeCompare(a.date));
 else {
  const academic=tab==='event'&&!category&&!sort;
  const rank=p=>Number(academic&&!['article','preprint'].includes(p.kind))*2+Number(['seen','registered'].includes(p.basis));
  l.sort((a,b)=>rank(a)-rank(b)||b.date.localeCompare(a.date)||a.id.localeCompare(b.id))
 }
 return l
}
function noPapers(){
 const fallback=()=>blank(t('没有符合条件的文献','No matching works'),t('试试地震的其他译名、英文关键词或更少的筛选条件。','Try another name, an English keyword or fewer filters.'),true);
 if(!search||tab==='shelf')return fallback();
 const plan=compileSearch(search);
 if(plan.id){
   const link=plan.id.split('/')[1]?linkOut('https://doi.org/'+plan.id.split('/').map(enc).join('/'),t('在 DOI 官网核查','Check at DOI.org')+ic('upRight',14),'line'):'';
   return blank(t('没有符合条件的 DOI','No matching DOI'),t('请核对 DOI 与筛选条件。尚未收录的题录可在“来源与方法”中提交。','Check the DOI or filters. Suggest a missing work under Methods.'),true)+(link?`<div class="empty-lookup">${link}</div>`:'')
 }
 if(!plan.candidates?.length||tab!=='library')return fallback();
 const cases=plan.candidates.map(i=>byId.get(i)).filter(Boolean);
 if(!cases.length)return fallback();
 const total=cases.reduce((n,e)=>n+e.n,0);
 const ordered=cases.sort((a,b)=>paperCount(b)-paperCount(a)||b.n-a.n||b.u.localeCompare(a.u)).slice(0,3);
 const broad=plan.parts.filter(x=>x.date||x.place||x.hard).map(x=>x.label).join(' ');
 const hint=total?t('震例已收录，当前关键词或筛选条件下没有找到匹配文献。','The earthquake is tracked. No works match these terms and filters.'):t('震例已开始追踪，尚无已核实归属的文献。可在震例页关注后续更新。','Tracking has started. Follow the event for publications once their association is verified.');
 return `<div class="blank matched-events">${ic('book',26)}
   <h3>${t('没有符合条件的文献','No matching works')}</h3><p>${hint}</p>
   <div class="empty-cases">${ordered.map(e=>`<a href="${eventURL(e.i)}"><span><strong>${esc(label(e))}</strong><small>${esc(e.d)} · M ${f1(e.m)} · ${abbr(e.i)}</small></span><b>${fmt(e.n)} ${t('条资料','works')} ${ic('next',14)}</b></a>`).join('')}</div>
   ${total&&broad&&(broad!==search||category||method||term||year||journal||cas||jcr)?`<button class="line" type="button" data-act="broaden" data-value="${esc(broad)}">${t('只查','Search only')} ${esc(short(broad,30))}</button>`:`<button class="line" data-act="reset">${t('清除筛选','Clear filters')}</button>`}
 </div>`
}
// Data platform names do not participate in journal rankings or article counts.
function archiveCategory(k){return k==='data'||k==='preprint'||k==='report'||k==='conference'}
function archiveName(p){
 if(!archiveCategory(p.kind))return '';
 if(p.kind==='report'&&p.id.startsWith('10.3133/'))return 'USGS';
 const j=p.journal||'';
 for(const [re,name] of [[/^Zenodo(?: |$)/i,'Zenodo'],[/^Mendeley(?: Data)?$/i,'Mendeley Data'],
    [/^U\.S\. Geological Survey$/,'USGS'],[/^NOAA National (Centers|Geophysical)/,'NOAA NCEI'],
    [/^Istituto Nazionale di Geofisica/,'INGV'],[/^Designsafe-CI$/i,'DesignSafe'],
    [/^(?:Geodetic|Seismological) Facility for the Advancement of Geoscience/,'EarthScope'],
    [/^International Federation of Digital Seismograph Networks/,'FDSN'],[/^4TU\./,'4TU.ResearchData'],
    [/^figshare$/i,'figshare']])if(re.test(j))return name;
 return !j||/^(?:Root|Repository|None)$/i.test(j)?'—':j;
}
function archiveTools(rows){
 if(!archiveCategory(category))return '';
 const totals=new Map();
 for(const p of rows)if(p.kind===category){
    const key=archiveName(p);totals.set(key,(totals.get(key)||0)+1)
 }
 if(repository&&!totals.has(repository))totals.set(repository,0);
 const choices=[...totals].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0])).map(([key,n])=>[key,(key==='—'?t('其他资料库','Other archive'):key)+' · '+fmt(n)]);
 if(!choices.length)return '';
 const prompt=category==='conference'?t('全部会议与论文集','All proceedings'):category==='report'?t('全部报告与简报来源','All report sources'):category==='preprint'?t('全部预印本平台','All preprint servers'):t('全部资料平台','All archives');
 const hint=category==='conference'?t('会议论文与会议摘要单列统计。','Conference papers and abstracts are counted separately.'):category==='report'?t('机构报告与科研简报单列统计。','Agency reports and research briefings are counted separately.'):
    category==='preprint'?t('这里只列独立预印本。已有正式版的稿件可用原 DOI 在全部文献中查找。','Preprints with a published match appear under the article. Search all works by either DOI.'):
    t('版本合并展示，资料单列统计。','Versions are grouped. Data are counted separately.');
 return `<section class="archive-selector">${select('repository',prompt,choices,repository,'layers')}
 <span>${hint}</span></section>`
}
function geonetTools(rows){
 const g=meta.geonet;
 if(!g||category!=='data'||repository&&repository!=='PANGAEA'||!(active===g.event||tab==='library'&&repository==='PANGAEA'))return '';
 const stationMap=new Map();
 for(const p of rows){
   if(p.kind!=='data'||p.journal!=='PANGAEA'||!p.events.includes(g.event))continue;
   const station=/GEONET station (\d{4}) during the 2011 Tohoku/.exec(p.title)?.[1];
   if(station)stationMap.set(station,p.id)
 }
 if(!stationMap.size)return '';
 const area=$('#edits');
 area.insertAdjacentHTML('beforeend',`<section class="geonet-tools" id="geonet">
 <div><strong>GEONET · 1 Hz PPP</strong><span>${t('日本东北地震','Tohoku')} · 2011-03-11</span></div>
 <p>${t('日本时间 14:45–15:30 的精密单点定位位移序列。每站有独立 DOI，共 ','PPP displacement series, 14:45–15:30 JST. Individual DOIs for ')}${fmt(stationMap.size)}${t(' 站。',' stations.')}</p>
 <form id="geonet-finder"><label>${t('查站号','Station')}<input id="station-number" inputmode="numeric" maxlength="4" pattern="[0-9]{1,4}" autocomplete="off" placeholder="0015" aria-label="GEONET ${t('站号','station')}" required></label>
 <button type="submit">${t('打开单站','Station record')} ${ic('next',13)}</button><span role="status"></span></form>
 <nav>${g.collection?`<a data-act="paper" data-key="${esc(g.doi)}" href="${eventURL(g.event,g.doi)}">${t('资料说明','Overview')}</a>`:''}
 ${linkOut('https://doi.pangaea.de/10.1594/PANGAEA.914110?format=zip',t('整套下载 · ZIP','All stations · ZIP')+' '+ic('down',13))}
 <a href="${base('collections/geonet-2011.csv')}" download>${t('台站坐标 · CSV','Station index · CSV')} ${ic('down',13)}</a></nav>
 <small>Shu &amp; Xu (2020) · ${linkOut('https://doi.pangaea.de/10.1594/PANGAEA.914110','PANGAEA')} · ${linkOut('https://creativecommons.org/licenses/by/4.0/','CC BY 4.0')}<br>${t('CSV 为目录坐标。box-center 表示元数据范围的中心，不能当作精确测站坐标。','Catalogue coordinates only. A box-center is the midpoint of the metadata extent, not a survey position.')}</small></section>`);
 const form=$('#geonet-finder'),input=$('#station-number'),info=form.querySelector('[role=status]');
 form.oninput=()=>info.textContent='';
 form.onsubmit=e=>{
    e.preventDefault();const code=input.value.padStart(4,'0'),key=stationMap.get(code);
    if(!key){info.textContent=t('此资料集无该站号','Station not in this series');input.select();return}
    input.value=code;info.textContent='';showWork(key)
 }
}
function geonetEntry(e){
 const g=meta.geonet;
 if(!g||g.event!==e.id)return '';
 return `<a class="geonet-entry" href="${eventURL(e.id)}?kind=data&amp;repo=PANGAEA${english?'&amp;lang=en':''}#catalog">${ic('layers',16)}
 <span>GEONET · 1 Hz PPP<small>${fmt(g.count)} ${t('站 · 查站号或下载整套位移','sites · Station lookup and downloads')}</small></span>${ic('next',14)}</a>`
}
function depositDetail(p){
 if(p.kind!=='data')return '';
 const set=meta.geonet;
 const member=set&&p.events.includes(set.event)&&p.journal==='PANGAEA'&&
             (p.id===set.doi||/GEONET station \d{4} during the 2011 Tohoku/.test(p.title));
 const raw=p.depositType&&p.depositType!=='Dataset'?`<strong>DataCite · ${esc(p.depositType)}</strong> `:'';
 return `<p class="caution">${raw}${t('科研资料，未计入期刊论文。使用前请核对版本、数据说明和许可。','Research material, excluded from journal counts. Check the version, documentation and licence.')}</p>${member?geonetEntry({id:set.event}):''}`
}
function researchScope(rows,list){
 if(tab!=='library'||!ready||!meta.subjects)return '';
 const all=linkType?paperRows(rows,false,false,true):list;
 const subjects=all.reduce((n,p)=>n+Number(!p.events.length),0);
 if(!subjects&&!linkType)return '';
 const groups=[['',t('全部','All'),all.length],['linked',t('关联震例','Event-linked'),all.length-subjects],['subject',t('专题研究','By subject'),subjects]];
 const serial=Object.entries(meta.priority||{}).find(([,v])=>all.length&&all.every(p=>p.kind==='article'&&p.journal===v.journal));
 const label=t('按震例关联筛选','Filter by event link');
 return `<div class="scope-strip"><div role="group" aria-label="${label}">${groups.map(([value,name,count])=>`<button type="button" data-act="study-scope" data-value="${value}" aria-pressed="${linkType===value}">${name} <small>${fmt(count)}</small></button>`).join('')}</div>
 ${serial?`<a class="serial-feed" title="${t('订阅本刊地震与海啸研究','Subscribe to this journal’s earthquake and tsunami studies')}" href="${base('journals/'+serial[0]+'.xml')}" target="_blank" rel="noopener">${ic('rss',14)} ${serial[0].toUpperCase()} RSS</a>`:''}</div>
 ${linkType==='subject'?`<p class="rank-caption">${t('含实验、方法和区域研究等。尚未核实具体震例的文献单独列出。','Includes experiments, methods and regional studies without a confirmed link to a catalogue event.')}</p>`:''}`
}
function filterPanel(rows){
 pickerRows=rows;
 const byJournal=!!(journal||cas||jcr);
 const canPick=byJournal||(!category||['research','article'].includes(category))&&rows.some(p=>p.kind==='article');
 const ranksMissing=!journals.available&&(cas||jcr||['impact','cas','jcr'].includes(sort));
 let list=paperRows(rows),n=list.length;const size=12;
 pageNo=Math.min(pageNo,Math.max(1,Math.ceil(n/size)));
 const isEv=tab==='event';
 const covered=search||term||method||year||linkType||shared?paperRows(rows,false,true):rows;
 if(!isEv)sideFilters(covered);
 const typeTabs=allKinds.map(k=>[k,kind(k),covered.filter(p=>p.kind===k).length]).filter(a=>a[2]||a[0]===category);
 if(category==='research')typeTabs.unshift(['research',t('论文与预印本','Papers & preprints'),covered.filter(scholarship).length]);
 const options=[['core',t('震源与观测专题','Source studies')],...methods().filter(([k])=>!isEv||current.g[k])];
 const present=new Set(rows.flatMap(p=>p.terms||[]));
 const words=(meta.terms||[]).filter(k=>present.has(k)).map(k=>[k,k]);
 const linkOptions=isEv?Object.entries(linkLabels()).filter(([k])=>rows.some(p=>evidenceType(p)===k)):[];
 const sharedCounts=isEv?relatedCounts(rows):[];
 const companions=[['only',t('只收于本震例','Only this event')],['any',t('与其他震例共同收录','Multiple events')],...sharedCounts.map(([i])=>[String(i),commonLabel(i)])];
 if(shared&&!companions.some(([k])=>k===shared))companions.push([shared,commonLabel(shared)]);
 const howMany=[term,method,year,isEv&&linkType,shared].filter(Boolean).length,primary=isEv&&!category;
 const orderLabel=primary?t('论文优先','Papers first'):t('发表时间','Newest');
 const byDate=primary?[['latest',t('按发表时间','Publication ↓')]]:[];
 const period=publicationWindow();
 const previous=$('.types')?.scrollLeft||0;
 $('#edits').innerHTML=`${isEv?tabstrip([['',t('全部','All'),covered.length],...typeTabs],'kind',category,'tabs types'):''}
 <div class="toolbar paper-tools"><strong>${ranksMissing?'–':fmt(n)} <span>${t('条结果','results')}</span></strong>
 ${canPick?`<button type="button" class="pick-journal ${byJournal?'chosen':''}" aria-haspopup="dialog" data-act="journals">${ic('journals',15)}${t('期刊','Journals')}${ic('chevron',13)}</button>`:''}
 <button class="fold-filters" type="button" data-act="filters" aria-expanded="${filtersOpen}" aria-controls="techniques">${ic('filter',15)}${t('筛选','Filter')}${howMany?' · '+howMany:''}</button>
 <div id="techniques" class="filter-choices ${filtersOpen?'show':''}">
 ${select('method',t('研究方向','Topic'),options,method)}
 ${words.length?select('term',t('观测与方法','Techniques'),words,term):''}
 ${select('year',t('文献日期','Date'),[['last7',t('近 7 天发表','Last 7 days')],['last30',t('近 30 天发表','Last 30 days')],['last90',t('近 90 天发表','Last 90 days')],...years()],year)}
 ${isEv&&(linkOptions.length>1||linkType)?select('evidence',t('关联依据','Matched by'),linkOptions,linkType):''}
 ${(sharedCounts.length||shared)?select('shared',t('共同震例','Also indexed under'),companions,shared):''}</div>
 ${byJournal||category||term||method||year||search||sort||linkType||shared?button('reset','close',t('清空','Clear'),'','','small-clear'):''}
 ${select('sort',orderLabel,[...byDate,['old',t('最早发表','Oldest')],['added',t('最近收录','Added ↓')],['notes',t('导读优先','Notes first')],...(canPick?journals.sortChoices():[])],sort,'sort')}</div>`;
 if(byJournal){
   const filters=[journal,cas?t('中科院 '+cas+'区','CAS '+cas):'',jcr?'JCR Q'+jcr:''].filter(Boolean);
   $('#edits').insertAdjacentHTML('beforeend',`<div class="active-journal"><button data-act="journals">${ic('journals',15)}<span>${filters.map(esc).join(' · ')}</span></button>
   ${button('clear-journal','close',t('清除期刊筛选','Clear journal filters'))}</div>`);
 }
 if(archiveCategory(category)){
   $('#edits').insertAdjacentHTML('beforeend',archiveTools(covered));
   if(!search&&!year&&!term&&!method&&!shared&&!linkType)geonetTools(rows)
 }
 if(tab==='library')$('#edits').insertAdjacentHTML('beforeend',researchScope(rows,list));
 if(ranksMissing){
   $('#results').innerHTML=blank(t('期刊指标暂时无法载入','Journal metrics are unavailable'),t('已保留筛选条件。重试或只按刊名查看。','Your filters are saved. Retry or continue by journal name only.'))+
    `<div class="actions metric-recovery"><button class="primary-button" data-act="retry">${t('重试','Retry')}</button><button class="line" data-act="skip-metrics">${t('清除分区与指标排序','Remove indicator filters and sort')}</button></div>`;
   return
 }
 if(['impact','cas','jcr'].includes(sort)||cas||jcr){
   $('#edits').insertAdjacentHTML('beforeend',`<p class="rank-caption">${journals.attribution()} · ${journals.policy()}</p>`);
 }
 if(sort==='volume')$('#edits').insertAdjacentHTML('beforeend',`<p class="rank-caption">${t('按当前结果中每本期刊收录的论文数降序排列。','Journals ordered by their article count in these results.')}</p>`);
 if(period)$('#edits').insertAdjacentHTML('beforeend',`<p class="period-label">${ic('calendar',14)} ${period.join(' – ')} · ${t('只看有完整发表或公开日期的记录','Only records with a full publication or release date')}</p>`);
 if(shared){
    const pair=byId.get(+shared);
    const caption=shared==='only'?t('只列出目前仅归入这一场的资料。','Currently indexed under this event alone.'):t('包括共同序列和对比案例，具体关系可在文献详情核对。','Includes sequences and comparison cases. See the match evidence for each work.');
    $('#edits').insertAdjacentHTML('beforeend',`<div class="shared-info"><div>${pair?`<a href="${eventURL(pair.i)}">${t('共同收录于','Also indexed under')} ${esc(commonLabel(pair.i))} ${ic('arrow',13)}</a>`:(!['only','any'].includes(shared)?`<strong>${t('未找到震例','Event unavailable')} ${esc(abbr(shared))}</strong>`:'')}<p>${caption}</p></div><button data-act="clearShared" aria-label="${t('清除共同震例筛选','Clear event filter')}">${ic('close',16)}</button></div>`)
 }
 if(search)$('#edits').insertAdjacentHTML('beforeend',searchTokens());
 if((isEv||tab==='library')&&(byJournal||shared||term||method||year||search||sort||linkType||archiveCategory(category)||(isEv&&category))){
    $('#edits').insertAdjacentHTML('beforeend',`<div class="filtered-actions"><button data-act="filterLink">${ic('copy',13)}${t('复制筛选链接','Copy filtered link')}</button>${n?`<button data-act="risall">${ic('down',14)}${t('导出','Export')} ${fmt(n)} ${t('条 RIS','as RIS')}</button>`:''}</div>`)
 }
 const pairName=$('#shared')?.closest('.select')?.querySelector('span');
 if(pairName&&byId.has(+shared)){
   pairName.textContent=abbr(+shared);
   pairName.title=commonLabel(shared)
 }
 const strip=$('.types');
 if(strip){
   const fade=()=>strip.classList.toggle('more-right',strip.scrollWidth>strip.scrollLeft+strip.clientWidth+1);
   strip.addEventListener('scroll',fade,{passive:true});
   strip.scrollLeft=previous;fade();
   const item=strip.querySelector('[aria-pressed=true]');
   if(item&&strip.scrollWidth>strip.clientWidth){
    const pos=item.getBoundingClientRect(),view=strip.getBoundingClientRect();
    if(pos.left<view.left||pos.right>view.right)strip.scrollLeft+=pos.left-view.left-(view.width-pos.width)/2;
   }
 }
 const part=list.slice((pageNo-1)*size,pageNo*size);
 $('#results').innerHTML=part.length?part.map(pcard).join('')+pager(n,size):
 noPapers()
}

function agencyUrl(key,s){
 if(key==='usgs')return 'https://earthquake.usgs.gov/earthquakes/eventpage/'+enc(s.id);
 if(key==='emsc')return 'https://www.seismicportal.eu/eventdetails.html?unid='+enc(s.id);
 if(key==='noaa')return 'https://www.ngdc.noaa.gov/hazel/view/hazards/earthquake/event-more-info/'+s.id.replace('ncei-','');
 const dt=beijing(s.t).slice(0,10);
 return 'https://data.earthquake.cn/datashare/report.shtml?PAGEID=earthquake_subao&begtime='+dt+'&endtime='+beijing(Date.parse(s.t)+86400000).slice(0,10)
}
const agency=k=>({usgs:'USGS',emsc:'EMSC',cenc:t('中国地震台网','CENC'),noaa:'NOAA'})[k]||k;
function readingRoute(route){
 if(!route)return '';
 return `<details class="reading-route" id="compare" ${location.hash==='#compare'?'open':''}>
 <summary><span>${ic('book',16)} ${t('对照阅读','Compare')}</span><strong>${esc(t(...route.title))}</strong>${ic('chevron',16)}</summary>
 <div class="route-body"><p>${esc(t(...route.intro))}</p>
 <ol>${route.items.map(([key,cn,en,cnNote,enNote],i)=>{
  const row=findWork(evPapers,key);
  if(!row)return '';
  return `<li><a href="${eventURL(active,key)}" data-act="paper" data-key="${esc(key)}">
   <span class="route-n">${String(i+1).padStart(2,'0')}</span>
   <div><strong>${esc(t(cn,en))}</strong> ${esc(t(cnNote,enNote))}<small>${esc(row.journal)} ${journals.inline(row)} · ${esc(row.date)} · ${kind(row.kind)}</small></div>
   ${ic('arrow',15)}</a></li>`
 }).join('')}</ol><div class="route-footer"><small>${t('依原文整理 · 点击任一条查看导读和来源','Based on original sources · Select a row for notes and evidence')}</small><button data-act="share" data-link="${eventURL(active)}#compare">${ic('share',14)} ${t('分享对照','Share')}</button></div></div></details>`
}
function productLinks(full){
 const record=full.solutions?.usgs;
 if(!record?.products?.length)return '';
 const names={'finite-fault':t('有限断层模型','Finite-fault model'),'moment-tensor':t('矩张量解','Moment tensor'),shakemap:t('地震动分布','ShakeMap')};
 return `<div class="usgs-products"><h3>${t('USGS 震源与地震动资料','USGS source products')}</h3>
 ${record.products.filter(v=>Object.hasOwn(names,v)).map(v=>linkOut(agencyUrl('usgs',record)+'/'+v,names[v]+ic('upRight',13),'product')).join('')}
 <small>${t('机构数据产品，单独列出，不计入论文数。','Agency products are separate from publications.')}</small></div>`
}
function lookupInfo(lookup){
 const last=lookup?beijing(lookup.checked):'';
 return `<details class="lookup-info">
 <summary>${t('自动检索记录','Search history')}</summary>
 ${current?.tracked?`<p>${t('重点轮查地名','Priority query')} · <span>${esc(current.tracked.join(' / '))}</span></p>`:''}
 <p>${t('文献综合检索','Literature search')}<br><time>${beijing(meta.at)} · UTC+8</time></p>
 ${lookup?`<p>${t('最近按震例补查','Last event search')}<br><time>${last} · UTC+8</time></p>
 <p>Crossref · ${t('题名检索','Title search')}<br><span>${esc(lookup.query)}</span></p>
 <p>${t('仅记录收到检索结果的时间。仍需核对地名、日期和震级。','This timestamp records a response. Location, date and magnitude are checked separately.')}</p>`:
 `<p>${t('全库新文献会与本震例比对，尚无单独检索的成功记录。','New records are checked against this event. No completed event-specific search is logged yet.')}</p>`}
 <a href="${base(paths.about)}#checks">${t('查看各来源状态','Source status')} ↗</a>
 </details>`;
}
function eventHead(e,full,comparison,lookup,figure){
 const c=full.solutions;
 const list=[full.src,...Object.keys(c).filter(k=>k!==full.src)];
 const links=list.map(k=>`<div class="solution"><span>${linkOut(agencyUrl(k,c[k]),agency(k)+ic('upRight',12))}</span>
 <strong>${esc(/^mw/i.test(c[k].type)?'Mw':c[k].type||'M')} ${f1(c[k].m)}</strong><span>${c[k].z!=null?c[k].z+' km':'–'}</span></div>`).join('');
 const sib=e.s?atlas.filter(v=>v.s===e.s&&v.i!==e.i):[];
 const commonN=new Map(relatedCounts(evPapers.filter(scholarship)));
 const focus=Object.keys(e.g).filter(k=>k!=='other').sort((a,b)=>e.g[b]-e.g[a]);
 return `<div class="wrap detail">
 <div class="crumb"><a href="${esc(directories.get(entry)||base())}" ${directories.has(entry)?'data-act="return-directory"':''}>${ic('back',15)} ${t('震例目录','Earthquakes')}</a> / <span>${abbr(e.i)}</span><div class="crumb-sync">${lastSync()}</div></div>
 <section class="event-banner">
 <div class="ev-lead">
 <div class="ev-time">${ic('calendar',16)} <time datetime="${esc(full.t)}">${beijing(full.t)} ${t('北京','UTC+8')}</time><i></i><time datetime="${esc(full.t)}">${dateTime(full.t)} UTC</time></div>
 <h1>${esc(label(e))}${!english&&!e.z.match(/震|Ⅰ|Ⅱ/)?'地震':''} <span>${e.mt} ${f1(e.m)}</span></h1>
 <p class="ev-place"><span>${esc(english?e.z:e.e)}</span><span>${coord(e.lat,true)} ${coord(e.lon,false)}</span>${full.z!=null?'<span>'+t('深度 ','Depth ')+full.z+' km</span>':''}</p>
 <div class="actions"><button class="primary-button ${saves.has(e.i)?'followed':''}" data-act="follow" data-key="${e.i}" aria-pressed="${saves.has(e.i)}">${ic(saves.has(e.i)?'check':'bookmark',16)}${saves.has(e.i)?t('已关注','Following'):t('关注震例','Follow')}</button>
 <button class="line" data-act="rss">${ic('rss',16)} ${t('订阅','RSS')}</button>
 <button class="line" data-act="share" data-link="${eventURL(e.i)}">${ic('share',16)} ${t('分享','Share')}</button></div>
 </div>
 <div class="localmap" id="detail-map" aria-label="${t('震中位置示意','Epicentre map')}"></div></section>
 <div class="case-layout">
 <div class="case-overview"><section class="summary-block"><h2>${t('震例资料','Event sources')}</h2>
 ${links}<p class="caption">${t('主显示采用','Preferred source')} ${agency(full.src)}${t('。各机构的震级标度和震源解可有差异。','. Magnitude scales and solutions may differ.')}</p>
 ${full.viaCoseis?`<p class="caption">${t('由 JPL 的卫星形变产品回查 USGS 目录后补录。','Included after matching JPL satellite products to USGS origins.')} ${full.coseis?`<a href="#observations">${t('查看观测资料','View observations')}</a>`:''}</p>`:''}
 ${full.retiredWitness?`<p class="caption">${t('原补录依据已撤下，保留台网记录和震例编号。','The original study has been withdrawn. The catalogue event keeps its ID.')}</p>`:''}
 ${full.discovered?`<p class="caption found-paper">${t('由论文回查台网目录后补录。','Identified by matching a publication to a seismic bulletin. ')}<a href="${esc(eventURL(e.i,full.discovered))}">${t('查看依据文献','View the matching work')} ${ic('arrow',12)}</a></p>`:''}
 ${productLinks(full)}
 ${lookupInfo(lookup)}
 ${full.wave?linkOut('https://www.ngdc.noaa.gov/hazel/view/hazards/tsunami/event-more-info/'+full.wave.id,ic('tsunami',16)+' NOAA '+(full.wave.valid===4?t('海啸记录','tsunami record'):t('可能海啸记录','probable tsunami'))+' '+ic('upRight',13),'noaa'):''}
 ${full.ncei&&full.src!=='noaa'?linkOut('https://www.ngdc.noaa.gov/hazel/view/hazards/earthquake/event-more-info/'+full.ncei,'NOAA '+t('显著地震记录','earthquake data')+' '+ic('upRight',13),'noaa'):''}
 </section>
 ${observations.markup(full,geonetEntry(full)+inventoryView.buttons(full,meta))}
 ${sib.length?`<section class="summary-block"><h2>${t('同一序列','Related events')}</h2>${sib.map(v=>`<a class="sibling" href="${eventURL(v.i)}">${esc(label(v))} ${ic('arrow',13)}<small>${v.d} · ${v.mt} ${f1(v.m)}</small></a>${commonN.has(v.i)?`<a class="common-papers" href="${eventURL(e.i)}?shared=${v.i}&amp;kind=research#catalog">${t('两场共同收录','Papers in both')} · ${fmt(commonN.get(v.i))} ${ic('next',12)}</a>`:''}`).join('')}</section>`:''}
 ${focus.length?`<section class="summary-block breakdown"><h2>${t('研究方向','Topics')}</h2>${focus.slice(0,9).map(k=>`<button data-act="method" data-value="${k}" aria-pressed="${method===k}"><span>${esc(topics[k])}</span><i><b style="width:${Math.max(4,100*e.g[k]/e.g[focus[0]])}%"></b></i>${fmt(e.g[k])}</button>`).join('')}<p class="caption">${t('一篇研究可以有多个方法标签。','Methods may overlap.')}</p></section>`:''}
 <div class="action-group">${e.n?`<button class="line" data-act="risall">${ic('down',14)}${t('导出筛选结果 · RIS','Export filtered RIS')}</button>`:''}
 <button class="line" data-act="shareText">${ic('copy',14)}${t('复制分享文案','Copy digest')}</button></div>
 </div>
 <section class="case-main" id="catalog">
 <div id="changes">${deltaBar(e)}</div>
 <div class="ttl case-title"><h2>${t('相关文献','Related works')}</h2><span class="count">${fmt(e.n)}</span>${paperCount(e)?`<button data-act="overview" class="overview-button">${ic('graph',16)}${t('研究概览','Overview')}</button>`:''}</div>
 <p class="caption case-caption">${fmt(e.k.article)} ${t('篇期刊论文','journal articles')} · ${fmt(e.k.preprint)} ${t('篇独立预印本','standalone preprints')} · ${fmt(e.n-paperCount(e))} ${t('份其他资料','other items')} <button class="cross-query" data-act="cross">${ic('search',13)}${t('跨库核查','Cross-check')}${verificationLeads.length?' · '+t('待核 ','leads ')+fmt(verificationLeads.length):''}</button><span class="count-note">${t('同一研究的不同版本合并计数。序列研究也会出现在相关震例下。','Versions count once. Sequence studies can appear under multiple events.')}</span></p>
 ${e.finite?linkOut(agencyUrl('usgs',full.solutions.usgs)+'/finite-fault',ic('waves',15)+' USGS · '+t('有限断层模型','Finite-fault model')+ic('upRight',12),'quick-product'):''}
 ${imaging.markup(figure,e.i)}
 ${readingRoute(comparison)}
 ${e.n?searchBox(t('搜题名、作者、方法或 DOI','Search within this event')):''}
 <div id="edits"></div><div id="results" aria-live="polite"></div>
 </section></div></div>`;
}
async function eventFiles(id){
 const e=byId.get(id);
 if(!e)throw Error('Missing event');
 return Promise.all([read('e/'+id+'/info.json'),e.n?loadPaperList(id):[]])
}
function detail([data,rows]){
 current=byId.get(active);
 evInfo=data.event;evPapers=rows;extraNames=data.searchNames||[];verificationLeads=data.leads||[];
 $('#main').innerHTML=eventHead(current,evInfo,data.compare,data.lookup,data.imaging);
 imaging.attach(data.imaging,current.i);
 if(location.hash==='#observations')requestAnimationFrame(()=>$('#observations')?.scrollIntoView());
 if(location.hash==='#imaging')requestAnimationFrame(()=>$('#imaging')?.scrollIntoView());
 if(location.hash==='#overview'&&paperCount(current)&&!query.get('paper'))overview();
 if(location.hash==='#catalog')requestAnimationFrame(()=>$('#catalog')?.scrollIntoView());
 if(location.hash==='#compare')requestAnimationFrame(()=>$('#compare')?.scrollIntoView());
 observeMap($('#detail-map'),atlas,current,'event');
 if(rows.length)filterPanel(rows);else{
   $('#results').innerHTML=blank(t('暂未匹配到公开文献','No public matches yet'),t('这场地震已纳入追踪。数据库可能有索引延迟，或地名和年份不足以确认归属。可关注本震例，今后新增的资料会显示在这里。','This event is tracked. Indexing delays or insufficient location evidence may explain the absence of matches. Follow the event for future records.'))+
    `<a class="more" href="${base(paths.library+'&q='+enc(current.e.split(',')[0]))}">${t('在文献库中尝试检索','Try library search')} ${ic('arrow')}</a>`;
 }
}
// One history entry per visit. Change either side in place so Back returns
// to the directory even after several choices.
function pairURL(events){
 return base('?pair='+events.map(e=>e.i).join(',')+(english?'&lang=en':''))
}
function recordPair(events,add=false){
 const url=new URL(location.href);
 if(events)url.searchParams.set('pair',events.map(e=>e.i).join(','));
 else url.searchParams.delete('pair');
 if(add)history.pushState({atlasEntry:entry,comparison:true},'',url);
 else history.replaceState(history.state,'',url);
 mainKey=pageKeyOf(url);query=url.searchParams;
}
function openPair(preset,initial){
 const suggested=D.researchFocus(atlas,meta.at,quickMin);
 const events=[];
 if(preset!=null){
   if(/^\d+,\d+$/.test(preset))for(const id of preset.split(',')){
     const e=byId.get(+id)||byId.get(+meta.redirects?.[id]);
     if(e&&!events.includes(e))events.push(e);
   }
   if(events.length!==2){
     recordPair(null);
     notify(t('请指定两个不同的有效震例编号。','Choose two distinct valid event IDs.'));return
   }
 }else{
   const first=byId.get(selectedId)||suggested[0]||atlas.find(paperCount);
   const next=suggested.find(e=>e!==first)||atlas.find(e=>e!==first&&paperCount(e));
   if(!first||!next)return;
   events.push(first,next)
 }
 const revision=meta.revision;
 let fresh=preset==null;
 const file='comparison.json?v='+enc(revision);
 window.QuakeComparison.open({events,all:atlas,suggested,topics,asOf:beijing(meta.at).slice(0,10),
   t,ic,abbr,esc,fmt,label,match:q=>compileSearch(q).event,eventURL,total:paperCount,recent:e=>D.recentCount(e,meta.at),
   showDialog,initial,setPair:items=>{recordPair(items,fresh);fresh=false},copyLink:items=>copy(pairURL(items)),readIndex:async()=>{
     const data=await read(file);
     if(data.revision!==revision||!data.topics||!data.shared){
       localFiles.delete(file);
       throw Error('Comparison index does not match this catalogue')
     }
     return data
   }})
}
function showDialog(content,cls=''){
 disposeMap();
 const d=$('#modal');
 d.dataset.view=String(view);
 if(!d.open)focusBefore=document.activeElement;
 if($('#toast'))document.body.append($('#toast'));d.className=cls;d.innerHTML=`<div class="dialog-panel">${button('close','close',t('关闭','Close'),'autofocus','','square dismiss')}${content}</div>`;
 const heading=d.querySelector('.dialog-panel > .eyebrow, .paper-dialog > .p-line');
 if(heading){
   const bar=document.createElement('div');bar.className='dialog-bar';
   bar.append(heading,d.querySelector('.dismiss'));d.prepend(bar);
 }
 if(!d.open)d.showModal();d.scrollTop=0;document.documentElement.classList.add('locked');
}
function clearPaperQuery(){
 const url=new URL(location.href);
 if(url.searchParams.has('paper')){
   url.searchParams.delete('paper');
   history.replaceState({atlasEntry:entry},'',url);
   query=url.searchParams
 }
}
function finishDialog(){
 if(modal.open)return;
 disposeMap();
 if(Number(modal.dataset.view)!==view){modal.replaceChildren();return}
 document.documentElement.classList.remove('locked');
 activePaper=null;
 if(modal.classList.contains('pair-modal'))recordPair(null);
 if(modal.classList.contains('map-modal'))clearMapQuery();
 clearPaperQuery();
 const url=new URL(location.href);
 if((url.hash==='#overview'&&modal.classList.contains('study-modal'))||(url.hash==='#journals'&&modal.classList.contains('journal-picker'))){url.hash='';history.replaceState({atlasEntry:entry},'',url)}
 if(focusBefore?.isConnected&&document.activeElement===document.body)focusBefore.focus({preventScroll:true});
 focusBefore=null;
 if($('#toast'))document.body.append($('#toast'));$('#modal').replaceChildren();tidyMaps();
}
// DR-NTU uses the same main title for different earthquakes. A single
// summary and several waveforms are different resources, never revisions.
function gcapRow(key){
 const g=meta.gcap;
 return g&&key.startsWith(g.prefix)&&g.rows.find(r=>r[3]&&g.prefix+r[3]===key)
}
function gcapPanel(p){
 const g=meta.gcap;if(!g)return '';
 const target=gcapRow(p.id);
 if(!target&&p.id!==g.article&&p.id!==g.supplement)return '';
 const links=g.rows.filter(r=>r[3]),count=links.reduce((a,r)=>a+r[4],0);
 const selected=target||links[0];
 const related=(id,label)=>`<a href="${eventURL(null,id)}">${label} ${ic('upRight',12)}</a>`;
 const option=([n,stamp,,key])=>{
   const when=stamp?stamp.replace(/^(\d{4})(\d\d)(\d\d)_(\d\d)(\d\d)$/,'$1-$2-$3 $4:$5'):'';
   return `<option value="${n}"${n===selected[0]?' selected':''}>#${String(n).padStart(2,'0')} · ${esc(when)} · ${key?'SAC + PDF':'PDF'}</option>`
 };
 return `<section class="gcap" aria-labelledby="gcap-heading">
    <h3 id="gcap-heading">${t('缅甸 · 震源机制与波形','Myanmar · Focal mechanisms and waveforms')}</h3>
    <div class="gcap-stats">${t(`${g.rows.length} 份反演图 · ${links.length} 组波形 · ${fmt(count)} 个文件`,
    `${g.rows.length} inversions · ${links.length} waveform sets · ${fmt(count)} files`)}</div>
    <label for="gcap-select">${t('按原始事件编号查看','Browse by author event number')}</label>
    <select id="gcap-select">${g.rows.map(option).join('')}</select>
    <div id="gcap-result" aria-live="polite">${gcapResult(selected)}</div>
    <p>${t('时间取自作者标签，未换算时区。题名标为 2016–2021，补充图中 #85、#86 标为 2022 年。','Times follow author labels, without timezone conversion. The title says 2016–2021, but the PDFs label #85 and #86 in 2022.')}</p>
    <nav>${p.id===g.article?'':related(g.article,t('研究论文','Study'))}
    ${p.id===g.supplement?'':related(g.supplement,t('反演图集','All summaries'))}
    <a href="${base(g.path)}" download>${t('全部索引','Index')} · CSV ${ic('down',13)}</a></nav>
    <small>W. Fadil · DR-NTU (Data) · CC BY-NC 4.0</small>
 </section>`
}
function gcapResult([n,,file,code,total]){
 const key=meta.gcap.prefix+code;
 return `<div>${linkOut('https://researchdata.ntu.edu.sg/api/access/datafile/'+file,`#${n} · gCAP ${t('反演图','summary')} · PDF ${ic('upRight',13)}`)}
  ${code?linkOut('https://doi.org/'+key,`SAC · ${total} ${t('个文件','files')} ${ic('upRight',13)}`):''}</div>
  ${code?`<span>DOI　${esc(key)}</span>`:`<span>${t('该编号仅核到反演图，未查到对应波形 DOI。','Summary available. No verified waveform DOI for this number.')}</span>`}`
}
function gcapMember(p,id){
 const root=p.gcapOriginal||p;
 if(id===root.id)return root;
 if(!gcapRow(id)||!familyIds(root).includes(id))return p;
 const details=(root.versionDetails||root.versions||[]).find(v=>v.id===id);
 return {...root,...details,id,url:'https://doi.org/'+id,gcapOriginal:root,
    versions:familyIds(root).filter(k=>k!==id)}
}
function bindGcap(){
 const selector=$('#gcap-select');
 if(!selector)return;
 selector.onchange=()=>{
    const next=meta.gcap.rows.find(r=>r[0]===Number(selector.value));
    if(!next)return;
    if(next[3]&&activePaper&&gcapRow(activePaper.id)){
        const chosen=gcapMember(activePaper,meta.gcap.prefix+next[3]);
        if(chosen!==activePaper){
            activePaper=chosen;
            const u=new URL(location.href);
            u.searchParams.set('paper',chosen.id);
            history.replaceState({...history.state,paper:chosen.id},'',u);
            const top=modal.scrollTop;
            showDialog(noteBody(chosen),'reading');bindGcap();
            modal.scrollTop=top;$('#gcap-select')?.focus({preventScroll:true});
            return
        }
    }
    $('#gcap-result').innerHTML=gcapResult(next);
 }
}
function versionInfo(p){
 if(gcapRow(p.id))return '';
 const versions=[p,...(p.versionDetails||p.versions||[])].filter(k=>typeof k==='object');
 const included=new Set(versions.map(v=>v.id));
 const related=p.kind==='preprint'?[...new Set((p.related||[]).filter(v=>/^10\.\d{4,9}\/[-._;()/:a-z0-9%+]+$/i.test(v)&&!included.has(v)))].slice(0,6):[];
 const more=related.length?`<section class="note-block"><h3>${t('平台标注的其他版本','Other versions listed by the source')}</h3>
 <p class="caption">${t('这些 DOI 来自预印本登记记录，尚未在本站合并。发表状态与内容请到原站核对。','These links come from the source metadata and have not been merged. Check the publication status with the publisher.')}</p>
 ${related.map(v=>`<p class="doi-line">${linkOut('https://doi.org/'+v,v)}</p>`).join('')}</section>`:'';
 if(versions.length<=1)return more;
 return more+`<section class="note-block"><h3>${t('版本沿革','Publication history')}</h3>${versions.some(v=>v.inferred)?`<p class="version-hint">${t('存在根据题名、作者及摘要相似度推定的版本关系。请用下方 DOI 核对原文。','A version link is inferred from titles, authors and abstracts. Check the source identifiers.')}</p>`:''}${versions.sort((a,b)=>a.date.localeCompare(b.date)).map(v=>`<div class="version"><span>${esc(v.date)}</span><b>${kind(v.kind)}${v.revision?' v'+esc(v.revision):''}</b>${metaLink(v)}</div>`).join('')}</section>`
}
const noteLanguages=['both','zh','en'];
let noteView=storage.get('noteView','both');
if(!noteLanguages.includes(noteView))noteView='both';
function noteText(p){
 if(!p.en)return `<p lang="zh-CN">${esc(p.zh)}</p><p class="caption">${t('目前仅有中文导读。','Only the Chinese reading note is available.')}</p>`;
 const order=english?['en','zh']:['zh','en'];
 const language=k=>k==='both'?t('双语','Both'):k==='zh'?'中文':'EN';
 return `<div class="note-switch" role="group" aria-label="${t('导读语言','Note language')}">
   ${['both',...order].map(k=>`<button type="button" data-act="note-view" data-value="${k}" aria-pressed="${noteView===k}">${language(k)}</button>`).join('')}
 </div>${order.map(k=>`<p lang="${k==='en'?'en':'zh-CN'}" data-lang="${k}" ${noteView!=='both'&&noteView!==k?'hidden':''}>${esc(p[k])}</p>`).join('')}`
}
function setNoteView(key){
 if(!noteLanguages.includes(key))return;
 noteView=key;storage.set('noteView',key);
 for(const b of $$('.note-switch button'))b.setAttribute('aria-pressed',String(key===b.dataset.value));
 for(const p of $$('.note-summary [data-lang]'))p.hidden=key!=='both'&&p.dataset.lang!==key
}
function proofRows(p,names){
 const row=e=>`<a class="proof" href="${eventURL(e.i)}${samplePaper(p)?'#imaging':''}"><span>${esc(label(e))} · ${e.d} ${ic('upRight',13)}</span><small>${esc(english?proofEN(p.proof[p.events.indexOf(e.i)]):p.proof[p.events.indexOf(e.i)])}</small></a>`;
 let caption='';
 if(['10.1002/2015jb012426','10.1002/2015jb012427'].includes(p.id)&&p.proof.some(v=>v.startsWith('补充表'))){
  caption=`<p class="caption">${t('两篇研究共用 114 场地震。这里列出 2000 年起的 69 场，按第一篇补充表的原始行号标注。列入样本不代表论文专门分析了这场地震。','Both studies use the same 114 earthquakes. The 69 events since 2000 are numbered by row in the first study’s supplement. Inclusion indicates a sample, not a dedicated analysis.')} ${linkOut('https://authors.library.caltech.edu/records/67rjn-c2k13',t('核对补充表 S1、S2','Check Tables S1 and S2')+' ↗')}</p>`;
 }else if(p.id==='10.1016/j.epsl.2017.04.003'&&p.proof.some(v=>v.startsWith('多震例'))){
  caption=`<p class="caption">${t('此处仅列 2000–2009 年经 ISC 书目、USGS 有限断层档案及论文选样条件交叉核对的部分震例。现行模型可能已修订。论文明确排除了 2004 年苏门答腊特大地震。','This subset covers 2000–2009 events checked against the ISC bibliography, USGS finite-fault archive and study criteria. Current models may be revised. The paper explicitly excluded the great 2004 Sumatra event.')} ${linkOut('https://pubs.usgs.gov/publication/70188586',t('查看 USGS 出版记录','USGS publication')+' ↗')}</p>`;
 }
 const shown=names.length>7?4:names.length;
 const remaining=names.length-shown;
 return caption+names.slice(0,shown).map(row).join('')+(remaining?`<details class="more-evidence"><summary>${t('其余 '+remaining+' 场地震的关联依据','Evidence for '+remaining+' more events')}</summary>${names.slice(shown).map(row).join('')}</details>`:'');
}
function noteBody(p){
 const has=!!p.zh;
 const names=p.events.map(i=>byId.get(i)).filter(Boolean);
 if(active&&names.length>1)names.sort((a,b)=>Number(b.i===active)-Number(a.i===active));
 const other=!!p.translation;
 const description=has?(p.model==='整理'?t('据原文整理','Source-based note'):t('AI 摘要导读','AI reading note')):t('题录信息','Citation only');
 const title=jaReading(p)?pTitle(p):english&&enZh(p.title)?p.translation||p.title:p.title;
 const sub=title===p.title?p.translation:p.title;
 return `<div class="paper-dialog">
 <div class="p-line">${badge(p.kind)}${journals.venue(p,'note')}</div>
 <h2 id="dialog-title">${esc(title)}</h2>
 ${sub?`<p class="translation">${esc(sub)}</p>`:''}
 <p class="all-authors">${esc(p.authors.join(english?', ':' · '))}${p.authorCount?' … ('+p.authorCount+')':''}</p>
 ${p.organizations?.length?`<details class="credit-extra"><summary>${t('原题录混列的机构信息','Organisations listed alongside authors')} · ${p.organizations.length}</summary><ul>${p.organizations.map(n=>`<li>${esc(n)}</li>`).join('')}</ul><p>${t('引文导出已分开机构行，请以论文署名为准。','Citations omit these apparent affiliations. Confirm the byline in the original.')}</p></details>`:''}
 <div class="dates">${sourceLabel(p.basis)} ${p.date}${p.revision?' · v'+esc(p.revision):''} <i></i> ${t('首次收录','Indexed here')} ${p.added}</div>
 ${journals.note(p)}
 <div class="doi-line">${metaLink(p)} ${p.id.startsWith('10.')?button('doi','copy',t('复制 DOI','Copy DOI')):''}</div>
 ${p.mirror?linkOut(p.mirror,t('同一研究的其他发布页','Alternate release')+' '+ic('upRight',13),'noaa'):''}
 <div class="p-tags">${chips(p.tags,6,true)}</div>
 ${p.terms?.length?`<div class="term-line">${t('题名或摘要提及','Mentioned in title or abstract')}　${p.terms.map(k=>`<a href="${base('?tab=library&term='+enc(k))}">${esc(k)}</a>`).join(' · ')}</div>`:''}
 <section class="note-block note-summary"><h3>${ic('book')}${description}${isMachineNote(p)?`<small>${esc(p.model)}</small>`:''}</h3>
 ${has?noteText(p):
 `<p>${p.abstractAvailable?t('有摘要线索，双语导读还在整理。请先查阅原文。','A bilingual note is pending. Read the source for details.'):t('当前只有可核验的题录和主题信息，未据标题推断方法或结论。','Only citation and topic information are available. No conclusions have been inferred from the title.')}</p>`}
 ${p.kind==='conference'&&p.journal?.startsWith('EGU General Assembly')?`<p class="caution">${t('EGU 会议摘要。引用时请注明会议，另查是否已有期刊论文。','EGU meeting abstract. Cite the meeting and check for a subsequent journal article.')}</p>`:''}
 ${depositDetail(p)}
 ${p.kind==='preprint'?`<p class="caution">${t('预印本可能尚未完成同行评议。引用前请核对修订记录。','This preprint may not be peer reviewed. Check for a later version.')}</p>`:''}
 <div class="caption">${p.publisherTitle?t('题名据期刊。','Title supplied by the publisher. '):''}${isMachineNote(p)?p.publisherTitle?t('导读由模型辅助整理，引用时请核对原文。','AI-assisted notes. Check the source before citation.'):t('译名和导读由模型辅助整理。数值、断层参数和结论请以原文为准。','Machine-assisted. Check numbers, source parameters and conclusions against the original.'):t('引用前请核对原始出版记录。','Verify the publication record before citing.')}</div>
 </section>${gcapPanel(p)}${versionInfo(p)}
 <section class="note-block"><h3>${names.length?t('震例关联依据','Event association'):t('专题研究','Subject study')}</h3>${!names.length?`<p class="caption">${t('依据研究主题收录。暂未核实与库内某次地震的直接关联，不计入震例论文数。','Indexed by subject. A link to a specific earthquake has not been verified. This paper is excluded from event counts.')}</p>`:''}${p.proof.some(v=>v.startsWith('表 '))?`<p class="caption">${t('按原论文表中数据行核对，从 1 起算，不含表头。入选样本仅说明研究使用了这场地震。','Rows are numbered from 1, excluding headers. Inclusion means this earthquake was used as a sample.')}${p.id==='10.1093/gji/ggz081'?linkOut('https://academic.oup.com/view-large/136097941',t('查看表 1','View Table 1')+' ↗'):''}</p>`:''}${samplePaper(p)?`<a class="bp-all" href="${base('?scope=all&method=bp-figure')}">${t('打开 56 场反投影图解','Explore 56 back-projection plots')} ↗</a>`:''}${proofRows(p,names)}
 <p class="caption">${t('题录来源','Metadata')} · ${esc(p.sources.join(' / '))}</p></section>
 <div class="modal-actions">${linkOut(ext(p),(isIndexOnly(p)?t('访问索引','Open index'):t('查看原文','Open source'))+' '+ic('upRight'),'primary-button')}
 <button class="line" data-act="cite">${ic('copy',15)} ${t('复制引文','Copy citation')}</button>
 <button class="line" data-act="ris">RIS ${ic('down',15)}</button>
 <button class="line" data-act="bib">BibTeX ${ic('down',15)}</button>
 ${button('share','share',t('复制分享链接','Share'),`data-link="${esc(eventURL(active||p.events[0],p.id))}"`)}
 ${star(p.id,true)}</div></div>`;
}
const evidenceTerms=[
 ['补充表 S1 · 样本','Table S1 · Sample'],['多震例 · ISC 书目及 USGS 有限断层','Sample · ISC bibliography and USGS finite fault'],
 ['补充表 S2 · 样本', 'Table S2 · Sample'],['灾区关联', 'Affected area'],['机构简报', 'Institutional bulletin'],
 ['震中', 'Epicentre'],['团队发布页', 'Research group'],['时刻核对', 'Matched origin time'],
 ['标题地名', 'Title location'],['摘要地名', 'Abstract location'],['年份', 'year'],
 ['震级', 'magnitude'],['日期', 'date'],['双震序列 · 共同研究', 'Sequence study'],
 ['前震应力变化','Foreshock stress change'],['主震应力变化','Mainshock stress change'],['主震模型','Mainshock model'],
 ['序列中的强余震','Large aftershock in the sequence'],['强余震','Large aftershock'],['序列起点','Start of the sequence'],
 ['重点调查事件','Focus of survey'],['港区影响对比','Comparison of harbour impacts'],['板内走滑双震','Intraplate strike-slip doublet'],
 ['浅部逆冲与海啸','Shallow thrust rupture and tsunami'],['序列波形','Waveforms from the sequence'],
 ['ISC 书目','ISC Bibliography'],['年份及地点','year and place'],['年份及震级','year and magnitude'],['震名','event name'],['震例核对', 'Source review'],['版本关联', 'Linked version'],['影像样本', 'Image sample'],
 ['鲁甸', 'Ludian'],['景谷', 'Jinggu'],['漾濞', 'Yangbi'],
 ['同震滑动反演', 'Coseismic slip inversion'],['应力加载评估', 'Stress transfer'],['帕扎尔哲克', 'Pazarcık'],
 ['埃尔比斯坦', 'Elbistan'],['主余震重定位', 'Sequence relocation'],['红外信号对比', 'Infrared comparison'],
 ['摘要 · 走滑地震反投影验证','Abstract · Strike-slip back-projection test'],
 ['摘要 · 俯冲带大震反投影验证','Abstract · Megathrust back-projection test'],['图 3 · PEGSNet 主震波形回放','Fig. 3 · PEGSNet replay'],
 ['作者数据清单 · InSAR 滑动剖面','Data inventory · InSAR slip profile'],['作者代码说明 · 慢度增强反投影','Code notes · Slowness-enhanced back-projection'],
 ['配套模型 · 有限断层与 SSST 重定位','Supplement · Finite fault and SSST relocation'],['震后形变 · 熊本地震序列','Postseismic deformation · Kumamoto sequence'],
 ['沙雅', 'Shaya'],['塔吉克斯坦', 'Tajikistan']
];
function proofEN(z){
 let value=String(z||'').replace(/^子震源参数表 · 第 (\d+) 组 · (\d+) 个子源$/,(_,block,n)=>`Subevent parameters · Block ${block} · ${n} subevent${n==='1'?'':'s'}`).replace(/^表 (\d+) · 样本行 /,'Table $1 · Row ').replace(/^图 (\d+) · 主震$/,'Fig. $1 · Mainshock').replace(/^图 (\d+) · 余震机制$/,'Fig. $1 · Aftershock mechanism');
 for(const [cn,en] of evidenceTerms)value=value.replaceAll(cn,en);
 return value
}
function findWork(v,key){return v.find(p=>p.id===key||p.versions?.some(k=>(k.id||k)===key))}
async function showWork(key,historyUpdate=true){
 key=correctedId(key);
 const request=++opening;
 let p=findWork(evPapers,key);
 if(!p){
   const slim=paperMap.get(key)||recentRows.find(w=>w.id===key)||previewData?.rows.find(w=>w.id===key);if(!slim)return notify(t('未找到这条文献','Work not found'));
   try{p=slim.proof?slim:findWork(await loadPaperList(slim.events[0]),key)}catch{if(request===opening)notify(t('未能读取详情，请稍后重试','Details unavailable. Please try again.'));return}
 }
 if(request!==opening)return;
 if(!p)return notify(t('这条记录可能发生调整，请刷新页面','Record changed. Please reload.'));
 if(gcapRow(p.id)){
   const id=[key,search?.trim().replace(/^https?:\/\/doi\.org\//i,'').toLowerCase()].find(id=>id&&gcapRow(id)&&familyIds(p).includes(id)&&id!==p.id);
   if(id)p=gcapMember(p,id);
 }
 activePaper=p;
 if(historyUpdate){const u=new URL(location.href);u.searchParams.set('paper',p.id);history.pushState({paper:p.id,atlasEntry:entry},'',u)}
 showDialog(noteBody(p),'reading');bindGcap();
}
function leadPanel(){
 if(!verificationLeads.length)return '';
 return `<details class="source-hints"><summary>${t('待核线索','Unconfirmed leads')} · ${fmt(verificationLeads.length)}</summary>
 <p>${t('题名提到震区，但缺少足够信息确认是哪一次地震。请先核对原文里的发震时间或震中。这些线索不计入收录数量，也不发送到订阅。','The title names this region but the event is uncertain. Verify the origin time or epicentre in the source. These leads are excluded from counts and subscriptions.')}</p>
 <ol>${verificationLeads.map(p=>`<li>
 <small>${kind(p.kind)} · ${esc(p.date)} · ${esc(p.journal)}</small>
 ${linkOut(ext(p),esc(p.title)+' '+ic('upRight',12))}
 <span>DOI ${esc(p.id)}${p.checkedAt?' · '+t('上次查 DOI ','DOI checked ')+beijing(p.checkedAt):''}</span></li>`).join('')}</ol></details>`;
}
function crossLookup(){
 const e=current, origin=Date.parse(evInfo.t);
 const [a,b]=[-1,1].map(k=>new Date(origin+k*300000).toISOString());
 const params=new URLSearchParams({searchshape:'POLY',coordvals:'',start_year:a.slice(0,4),start_month:a.slice(5,7),start_day:a.slice(8,10),stime:a.slice(11,19),
    end_year:b.slice(0,4),end_month:b.slice(5,7),end_day:b.slice(8,10),etime:b.slice(11,19),minyear:'',maxyear:'',sortby:'day',publisher:'',authors:''});
 const isc='https://www.isc.ac.uk/cgi-bin/bibsearch.pl?'+params;
 const names=[...e.tracked||[],...extraNames,e.z,e.e].filter(Boolean);
 const zh=names.find(n=>/[\u3400-\u9fff]/.test(n));
 const en=names.find(n=>!(/[\u3400-\u9fff]/.test(n))&&/[a-zA-Z]/.test(n));
 const queries=[en&&e.u.slice(0,4)+' '+en+' earthquake',zh&&e.d.slice(0,4)+' '+zh+' 地震'].filter(Boolean);
 const xlink=ic('upRight',13);
 showDialog(`<p class="eyebrow">${abbr(e.i)} · ${e.u}</p><h2 id="dialog-title">${t('跨库核查','Cross-check sources')}</h2>
 <p class="dialog-intro">${esc(label(e))} · ${dateTime(evInfo.t)} UTC<br>${t('先用发震时刻查事件书目，再用地名补查不同译名的论文。外站结果需核对后才计入本库。','Search by origin time, then by place. External results still require event verification.')}</p>
 ${leadPanel()}
 <div class="xref">
 <h3>${linkOut(isc,t('国际地震中心 · 事件书目','ISC Event Bibliography')+xlink)}</h3>
 <p>${t('发震前后各 5 分钟，全球范围。请比对经纬度和震级。','Within five minutes of the origin worldwide. Check coordinates and magnitude.')} ${coord(e.lat,true)} ${coord(e.lon,false)} · ${esc(e.mt)} ${f1(e.m)}</p>
 <p>${linkOut('https://doi.org/10.31905/EJ3B5LV6','ISC · 10.31905/EJ3B5LV6')}</p>
 </div>
 <div class="xref"><h3>${t('中英文检索词','Search terms')}</h3>
 <div class="feeds">${queries.map(q=>`<div><a href="https://scholar.google.com/scholar?q=${enc(q)}" target="_blank" rel="noopener noreferrer">${esc(q)} ${xlink}</a>
 <button class="line" data-act="copy" data-link="${esc(q)}">${ic('copy',14)} ${t('复制','Copy')}</button></div>`).join('')}</div>
 <p>${t('点检索词打开 Google Scholar，也可复制到学校数据库。','Open a query in Google Scholar or copy it to a university database.')}</p></div>
 <div class="actions">${linkOut(repo+'/issues/new?template=paper.yml&event='+enc(abbr(e.i)),t('补充文献与纠错','Suggest a correction')+xlink,'line')}</div>`,'subscriptions');
}
function rssDialog(){
 const all=[...(active?[[t('本震例 · 近 30 天新发表','This event · past 30 days'),'e/'+active+'/recent.xml'],[t('本震例 · 论文与预印本，含补录','This event · papers incl. backfills'),'e/'+active+'/papers.xml'],[t('本震例 · 全部资料','This event · all records'),'e/'+active+'/feed.xml']]:[]),[t('近 30 天新发表 · 按发表日期','Past 30 days · publication date'),'recent.xml'],[t('震源与观测专题 · 近 30 天','Source studies · Past 30 days'),'sources.xml'],[t('震例论文与预印本 · 按收录日期','Event papers · date indexed'),'feed.xml'],[t('独立预印本 · 含专题','All standalone preprints'),'all-preprints.xml'],[t('独立预印本 · 仅震例','Event preprints'),'preprints.xml'],[t('研究报告 · 含专题','Research reports'),'reports.xml'],[t('震例期刊论文','Event articles'),'journals.xml'],[t('会议摘要与会议论文','Meetings and proceedings'),'conferences.xml'],[t('新增震例','New earthquakes'),'events.xml'],...['PNAS','GRL','EPSL'].map(v=>[v+t(' · 地震与海啸（含专题）',' · Earthquakes and tsunamis incl. subject studies'),'journals/'+v.toLowerCase()+'.xml']),...methods().map(([k,v])=>[v,'feeds/'+k+'.xml'])];
 showDialog(`<p class="eyebrow">QUAKEATLAS · RSS 2.0</p><h2 id="dialog-title">${t('订阅更新','Subscribe')}</h2>
 <p class="dialog-intro">${t('在 NetNewsWire 等阅读器中新建订阅并粘贴地址。“新发表”只收有明确日期的期刊论文和预印本。“含补录”也会推送刚找到的旧论文和新版本。','Paste a feed URL into NetNewsWire or another RSS reader. Publication feeds use verified release dates. Index feeds include newly found older works and revisions.')}</p>
 <div class="feeds">${all.map(([label,path])=>`<div><a href="${base(path)}" target="_blank" rel="noopener">${ic('rss',15)} ${esc(label)} ${ic('upRight',12)}</a><button class="line" data-act="copy" data-link="${base(path)}">${ic('copy',14)}${t('复制地址','Copy URL')}</button></div>`).join('')}</div>`)
}
let mapView=null;
function clearMapQuery(){
 const url=new URL(location.href);
 if(!url.searchParams.has('map'))return;
 for(const key of ['map','labels','plates','layer'])url.searchParams.delete(key);
 history.replaceState(history.state,'',url);
 mainKey=pageKeyOf(url);query=url.searchParams;
}
function openSharedMap(){
 const initial=window.QuakeMap.readView(query);
 if(!initial){
   clearMapQuery();
   notify(t('地图链接无效，已保留震例目录。','Invalid map link. The catalogue is still available.'));
   return
 }
 worldMap(initial)
}
function disposeMap(){
 mapView?.destroy();mapView=null;
}
function worldMap(initial){
 relief.recover();
 const filtering=!!(scope!=='focus'||region||mag||year||search||method||query.has('scope'));
 mapView=window.QuakeMap.open({
   all:atlas,subset:eventRows(),filtering,selected:byId.get(selectedId),
   base,version:new URL(mark).search,relief,label,t,esc,fmt,ic,abbr,eventURL,coord,
   match:q=>compileSearch(q).event,showDialog,initial
 })
}

let weeklyCopy='',weeklyURL='';
const weekShift=(iso,d)=>dateTime(Date.parse(iso+'T00:00:00Z')+86400000*d).slice(0,10);
function weekUrl(through,filter='all'){
 const target=new URL(base('weekly/'));
 if(through)target.searchParams.set('to',through);
 if(filter!=='all')target.searchParams.set('scope',filter);
 if(english)target.searchParams.set('lang','en');
 return target.href
}
async function weekFiles(params){
 const {through,months}=await read('weekly/dates.json'),selected=params.get('to')||'';
 const ok=/^\d{4}-\d\d-\d\d$/.test(selected)&&selected>='2000-01-01'&&selected<=through&&Number.isFinite(Date.parse(selected))&&weekShift(selected,0)===selected;
 const end=ok?selected:through,start=weekShift(end,-6),following=weekShift(end,7);
 const filter=['core','preprint'].includes(params.get('scope'))?params.get('scope'):'all';
 const keys=months.filter(k=>k>=start.slice(0,7)&&k<=end.slice(0,7));
 const records=(await Promise.all(keys.map(k=>read('weekly/months/'+k+'.json')))).flat()
   .filter(p=>p.date>=start&&p.date<=end).sort((a,b)=>b.date.localeCompare(a.date)||a.id.localeCompare(b.id));
 return {through,selected,ok,end,start,following,filter,records}
}
function week({through,selected,ok,end,start,following,filter,records}){
 const main=$('#main');
 const core=p=>p.tags.slice(0,2).some(x=>primaryTopics.has(x)),pre=p=>p.kind==='preprint';
 const items=records.filter(p=>filter==='core'?core(p):filter==='preprint'?pre(p):true);
 // Keep scientific studies at the front of the all-disciplines edition.
 items.sort((a,b)=>Number(core(b))-Number(core(a)));
 const groups=new Map();
 for(const p of items){
  const i=p.events[0];
  if(!groups.has(i))groups.set(i,[]);
  groups.get(i).push(p);
 }
 const tabs=[['all',t('全部','All'),records.length],['core',t('震源与观测','Source studies'),records.filter(core).length],['preprint',t('预印本','Preprints'),records.filter(pre).length]];
 const left=weekShift(end,-7),period=start+' – '+end;
 const count=items.filter(pre).length;
 const summary=t(`${fmt(groups.size)} 组震例 · ${fmt(items.length-count)} 篇期刊论文 · ${fmt(count)} 篇独立预印本`,`${fmt(groups.size)} event groups · ${fmt(items.length-count)} articles · ${fmt(count)} preprints`);
 const scopeLabel=filter==='all'?'':' · '+tabs.find(x=>x[0]===filter)[1];
 weeklyURL=weekUrl(end,filter);
 const text=[t('地震与海啸文献周报','Earthquake & tsunami literature')+scopeLabel,period,summary];
 const catalogueMag=e=>[e.src?.toUpperCase(),e.mt,f1(e.m)].filter(Boolean).join(' ');
 const heading=e=>label(e)+' · '+catalogueMag(e)+' · '+e.d;
 let contents='';
 for(const [i,rows]of groups){
  const e=byId.get(i);
  const n=[...groups.keys()].indexOf(i)+1;
  const latest=rows[0];
  text.push('',fmt(n)+'. '+heading(e)+t(' 本周 '+rows.length+' 篇',' · '+rows.length+' this week'),pTitle(latest),eventURL(i));
  contents+=`<section class="week-group" id="q${i}"><div class="week-title">
  <a href="${eventURL(i)}"><span class="week-id">${String(n).padStart(2,'0')}</span><strong>${esc(label(e))}</strong><span>${esc(catalogueMag(e))}</span>${ic('upRight',16)}</a>
  <p>${t('发震','Origin')} ${e.d} · ${t('本周','This week')} ${fmt(rows.length)}${t(' 篇','')}</p></div>
  ${rows.map(p=>{
   const title=pTitle(p),other=title===p.title?p.translation:p.title;
   const more=p.events.slice(1).map(key=>byId.get(key)).filter(Boolean),note=english?p.en:p.zh;
   return `<article class="week-work"><div class="p-line">${badge(p.kind)}${journals.venue(p,'week')}<time>${esc(p.date)}</time></div>
    <h3><a href="${eventURL(i,p.id)}">${esc(title)}</a></h3>
    ${other?`<p class="p-original">${esc(other)}</p>`:''}
    ${p.author?`<p class="authors">${esc(p.author)}${p.count>1?t(' 等 · 共 '+p.count+' 人',' et al. · '+p.count+' authors'):''}</p>`:''}
    ${note?`<p class="week-note">${isMachineNote(p)?'<span>AI</span> ':''}${esc(note)}</p>`:''}
    ${more.length?`<div class="week-also">${t('同时关联','Also indexed under')} ${more.length>8?t('另有 '+more.length+' 个震例，详见文献页',more.length+' more events in the article view'):more.map(v=>`<a href="${eventURL(v.i)}">${esc(label(v))} · ${v.d.slice(0,4)}</a>`).join(' / ')}</div>`:''}
    <div class="p-foot">${metaLink(p)}<a class="more" href="${eventURL(i,p.id)}">${t('作者与导读','Details')} ${ic('arrow',14)}</a></div>
   </article>`
  }).join('')}
  </section>`;
 }
 if(items.length)text.push('',t('震级取自标注的地震目录，论文保留作者给出的震级。','Event magnitudes follow the named catalogues. Titles retain the authors’ estimates.'));
 text.push('',t('阅读本期全部论文','Browse this edition'),weeklyURL);
 weeklyCopy=text.join('\n');
 main.innerHTML=`<section class="sublead"><div class="wrap week-heading">
  <div class="eyebrow">${ic('calendar',24)}</div>
  <h1>${t('一周震例文献','Weekly research')}</h1>
  <p>${t('按发表或公开日期汇总，震源与观测研究优先。旧论文补录时归回原来的一周。','Source and observation studies appear first. Earlier works return to their publication week.')}</p>
  <div class="actions"><button class="primary-button" data-act="weekly-copy">${ic('copy',16)} ${t('复制分享文案','Copy digest')}</button>
  <button class="line" data-act="weekly-link">${ic('share',16)} ${t('复制本期链接','Copy edition link')}</button>
  <button class="line" data-act="rss">${ic('rss',16)} ${t('订阅更新','Subscribe')}</button></div>
 </div></section>
 <div class="wrap weekly">
 <div class="week-main">
 <div class="week-date"><h2>${period}</h2>
 <div class="week-nav">${left>='2000-01-01'?`<a href="${weekUrl(left,filter)}">${ic('back',14)} ${t('上周','Previous')}</a>`:''}
 <label>${t('截至','Through')} <input id="week-end" name="week-end" type="date" min="2000-01-01" max="${through}" value="${end}"></label>
 ${end<through?`<a href="${weekUrl(following>through?through:following,filter)}">${t('下周','Next')} ${ic('arrow',14)}</a><a href="${weekUrl('',filter)}">${t('最新','Latest')}</a>`:''}</div></div>
 <div class="week-tabs">${tabs.map(([id,name,n])=>`<a href="${weekUrl(end,id)}" ${id===filter?'aria-current="page"':''}>${name} <b>${fmt(n)}</b></a>`).join('')}</div>
 <p class="week-count">${summary}</p>
 ${contents||blank(t('这段时间暂无匹配论文','No publications in this window'),t('可换一周，或查看全部研究方向。','Try a different date or scope.'))}
 </div>
 <aside class="week-aside"><h2>${t('本期震例','In this edition')}</h2>
 ${[...groups].map(([i,rows])=>`<a href="#q${i}"><span>${esc(label(byId.get(i)))} · ${byId.get(i).d.slice(0,4)}</span><b>${fmt(rows.length)}</b></a>`).join('')}
 <p>${t('震例旁标注机构和目录震级。论文题名保留作者使用的震级，两者可能不同。','Headings show the agency and its catalogue magnitude. The authors may report a different value.')}</p>
 <p>${t('双震和跨震例研究归入第一条关联震例，文中列出其余链接。只统计日期精确到日的论文与预印本。','Multi-event studies appear once, under their first association. Further links are shown with each work. Only full dates are counted.')}</p>
 <p>${t('导读据公开摘要整理，包含 AI 生成内容。请点开题名核对作者、来源与版本。','Reading notes may be AI-generated. Open a title for full authors, sources and version history.')}</p>
 ${lastSync()}</aside>
 </div>`;
 $('#week-end').onchange=evt=>{const el=evt.currentTarget;if(el.value&&el.checkValidity())navigate(weekUrl(el.value,filter))};
 if(/^#q\d+$/.test(location.hash))$(location.hash)?.scrollIntoView()
}
function issueText(code){
 const reason={'pending records':t('新稿已排队，下轮继续','New records queued for the next check'),'HTTP 429':t('来源限流','Rate limited'),TimeoutError:t('请求超时','Timeout'),ValueError:t('页面或题录未通过校验','Page or record validation failed'),
  'transfer budget':t('本轮到达查询时限','Time limit reached'),'page limit':t('本轮达到分页上限','Page limit reached'),'incomplete page':t('分页返回不全','Incomplete listing'),
  'new year pending':t('本年目录尚未发布，已查上年','Current year pending, checked previous year'),'HTTP 502':t('上游网关暂不可用','Upstream gateway unavailable'),'HTTP 403':t('上游未开放访问','Access restricted'),URLError:t('连接失败','Connection error'),'dense day':t('单日数据过密','Dense daily bulletin')};
 return reason[code]||t('查询未完成','Retrieval incomplete')
}
function probeReport(){
 const p=meta.probes||{};
 const clock=value=>Number.isFinite(Date.parse(value))?
   `<time datetime="${esc(value)}">${beijing(value).slice(5)}</time>`:'—';
 const row=(label,period,value)=>`<div><span>${label}</span><span>${period}</span><b>${clock(value)}</b></div>`;
 const bulletin=t('每 3 分钟','3 min'),priority=t('每 5 分钟','5 min');
 const stale=needsReview();
 return `<div class="probe-log">
 <div class="probe-lead"><div><strong>${t('文献综合检索','Literature search')}</strong> ${clock(meta.at)}</div>
 <span>${t('约每 30 分钟','About every 30 min')}</span>
 <span>${t('本轮新增','Added')} <b>${fmt(meta.added||0)}</b> ${t('条资料',meta.added===1?'record':'records')}</span></div>
 ${stale?`<p class="probe-warning">${t('本页的综合检索记录已超过 45 分钟，请查看运行记录确认进度。','The published search is over 45 minutes old. Check workflow progress above.')}</p>`:''}
 <div class="probe-rows">
 <div class="probe-heading"><span>${t('快查来源','Quick checks')}</span><span>${t('计划间隔','Interval')}</span><span>${t('本版最近成功','Last success')}</span></div>
 ${row('GRL · EPSL · PNAS',priority,p.journals)}
 ${row('EarthArXiv',priority,p.eartharxiv)}
 ${row('DataCite',priority,p.datacite)}
 ${row('USGS',bulletin,p.usgs)}
 ${row(t('中国地震台网','CENC'),bulletin,p.cenc)}
 </div>
 <p>${t('均为北京时间。快查发现新线索后可提前检索。表中时间随网站发布同步，后台可能已有更新。新增资料含旧文补录，零新增也会记录。','Times are UTC+8. Quick checks can trigger an earlier search. The table updates when the site is published. Additions may include older works. Empty searches are logged too.')}</p></div>`;
}
function originHistory(){
 const changes=meta.origin||[],last=changes[0];
 const trigger=r=>r.path==='events'?t('台网快查','Bulletins'):t('资料检索','Research');
 const caption=last?beijing(last.at).slice(5):t('暂无记录','No records yet');
 return `<details class="check-log recent-runs origin-changes"><summary>${ic('waves',16)}${t('服务器检索记录','Server checks')}<span>${caption}</span>${ic('chevron',12)}</summary>
 <div class="check-detail">
 <p>${t('有新线索时提前复核。新增题录包括期刊论文、预印本、数据集及报告，同一论文的不同版本在文库中合并展示。','New signals can trigger earlier checks. New records include papers, preprints, datasets and reports. Related versions are grouped in the library.')}</p>
  ${last?`<div class="history-line"><b>${t('北京时间','UTC+8')}</b><b>${t('查新内容','Type')}</b><b>${t('新增震例','Events')}</b><b>${t('新增题录','Records')}</b></div>
 ${changes.map(r=>`<div class="history-line"><time>${beijing(r.at).slice(5)}</time><span>${trigger(r)}</span><span>${fmt(r.events)}</span><span>${fmt(r.entries)}</span></div>`).join('')}` : ''}
 <p>${t('综合检索即使没有新增也会记录。台网快查仅在震例有变化时列入本表。下方另列 GitHub 检索记录。','Literature checks are logged even with no new records. Bulletin entries here indicate a change to the catalogue. GitHub checks are listed separately.')}</p>
 </div></details>`
}
function historyChecks(){
 const h=meta.historyCheck;
 if(!h)return '';
 const years=Object.entries(h.usgsM65),later=Object.entries(h.controlM65||{});
 const sum=entries=>entries.reduce((n,[,k])=>n+k,0);
 const count=sum(years),byYear=new Map();
 const early=atlas.filter(e=>e.u.slice(0,4)>='2000'&&e.u.slice(0,4)<'2010');
 const total=early.length,large=early.filter(e=>Math.max(...e.alt)>=6.5).length;
 for(const e of atlas){
  if(Math.max(...e.alt)<6.5)continue;
  for(const y of new Set([e.d.slice(0,4),e.u.slice(0,4)]))byYear.set(y,(byYear.get(y)||0)+1);
 }
 const period=entries=>'<div class="checked-years">'+entries.map(([year,n])=>{
  const total=byYear.get(year)||0;
  const label=year+t(' 年，本库 '+total+' 场，USGS 核对 '+n+' 场',', '+total+' in the index, '+n+' verified USGS events');
  const url=base('?scope=all&year='+year+'&min=6.5'+(english?'&lang=en':'')+'#catalog');
  return '<a href="'+esc(url)+'" title="'+label+'" aria-label="'+label+'"><small>'+year+'</small><b>'+fmt(total)+'</b><small>'+fmt(n)+'</small></a>';
 }).join('')+'</div>';
 return `<details class="check-log recent-runs historic-inventory"><summary>${ic('calendar',16)}${t('历史震例核对','Historical coverage')}<span>2000–2009 · ${fmt(total)} ${t('场','events')}</span>${ic('chevron',12)}</summary>
 <div class="check-detail">
 <p>${t('USGS 全球 M ≥ 6.5 的地震共 '+fmt(count)+' 场，逐年核对目录计数。合并多机构记录后，任一目录达到 6.5 级的有 '+fmt(large)+' 场，另有 '+fmt(total-large)+' 场较小地震可追溯到论文或预印本。','USGS reported '+fmt(count)+' M ≥ 6.5 earthquakes across the ten yearly checks. The combined catalogues include '+fmt(large)+' events reaching M6.5 and '+fmt(total-large)+' smaller events with published studies or preprints.')}</p>
 <p>${t('每年上方粗体数字是本库 M ≥ 6.5 的震例数，包含尚无论文的地震。下方为 USGS 核对数。点年份查看全部结果。','Bold numbers include all M ≥ 6.5 events in the index, even without papers. USGS counts appear below. Select a year to browse.')}</p>
 ${period(years)}
 ${later.length?'<p><b>2010–'+later.at(-1)[0]+'</b> · '+t('另按 USGS 事件编号逐条核对 '+fmt(sum(later))+' 场。',fmt(sum(later))+' additional earthquakes checked by USGS event ID.')+'</p>'+period(later):''}
 <p>${t('USGS 按 UTC 年份及本机构震级统计。本库保留各台网震级，按其中最大值筛选，年份匹配北京时间或 UTC。论文和台站资料另行核对。','USGS uses UTC and its own magnitudes. The index matches the largest agency magnitude and either UTC or UTC+8 for the year. Papers and stations are verified separately.')} ${linkOut(repo+'/blob/main/data/history-check.json',t('查看核对记录','Verification record')+ic('upRight',12))}</p>
 </div></details>`
}
function regionalChecks(){
 const state=meta.sources.domestic?.regional;
 if(!state?.recent?.journals)return '';
 const recent=state.recent,extra=state.extended;
 const list=Object.entries(recent.journals);
 const entry=(r,a)=>`<div><span>${esc(r.name)}</span><b>${fmt(r.count)}</b><time>${esc([r.latest,a?.latest].filter(Boolean).sort().pop()||'—')}</time></div>`;
 return `<details class="check-log recent-runs regional-checks"><summary>${ic('book',16)}${t('中文期刊补查','Chinese journals')}<span>OpenAlex · ${list.length} ${t('刊','titles')}</span>${ic('chevron',12)}</summary>
 <div class="check-detail"><p>${t('按刊源编号直接查索引。窗口内题录数为筛选前的返回量，最新日期是索引给出的发表日期。官网与索引分别检查，未返回数据仍可能有新论文。','Source IDs are checked against OpenAlex separately from publishers. Counts precede filtering. Publication dates come from the index, which may lag behind the journal.')}</p>
 <p>${esc(recent.since)} – ${esc(recent.through)} · ${t('核对时间','Checked')} ${beijing(recent.checked)}</p>
 <div class="regional-list"><div><span>${t('刊名','Journal')}</span><span>${t('窗口内','Records')}</span><span>${t('最新索引日期','Latest date')}</span></div>${list.map(([k,r])=>entry(r,extra?.journals?.[k])).join('')}</div>
 ${extra?`<p>${t('《内陆地震》和《武汉大学学报（信息科学版）》的最新日期同时参考 370 天的补查。','The two extra checks for Inland Earthquake and Wuhan University include up to 370 days for the date column.')} ${beijing(extra.checked)}</p>`:''}</div></details>`
}
function runHistory(){
 const rows=(meta.runs||[]).filter(r=>['schedule','workflow_dispatch'].includes(r.event)&&/^\d+$/.test(r.run));
 if(!rows.length)return '';
 const last=rows[0],autoRun=rows.find(r=>r.event==='schedule');
 const tag=r=>r.event==='schedule'?t('自动检索','Scheduled'):t('手动检索','Manual');
 return `<details class="check-log recent-runs"><summary>${ic('calendar',16)}${t('GitHub 检索记录','GitHub checks')}<span>${tag(last)} · ${beijing(last.at).slice(5)}</span>${ic('chevron',12)}</summary>
 <div class="check-detail">
 <p>${autoRun?t('上次 GitHub 定时检索','Last GitHub scheduled search')+' · '+beijing(autoRun.at):t('近期记录里暂无定时入库。','No scheduled ingestion in the recent log.')} · UTC+8</p>
 <div class="history-line"><b>${t('入库时间','Ingested')}</b><b>${t('触发方式','Trigger')}</b><b>${t('新增震例','Events')}</b><b>${t('新增题录','Records')}</b></div>
 ${rows.map(r=>`<div class="history-line"><time>${beijing(r.at).slice(5)}</time>${linkOut(repo+'/actions/runs/'+r.run,tag(r)+ic('upRight',12))}<span>${fmt(r.events)}</span><span>${fmt(r.entries)}</span></div>`).join('')}
 <p>${t('新增题录按标识计，可含历史补录和同一论文的新版本。跳过或未完成的任务请看右上方的运行记录。','New identifiers include historical additions and linked versions. See Runs for skipped or incomplete checks.')}</p>
 </div></details>`
}
function readingChecks(){
 const a=meta.ai,qa=meta.readingQuality;
 if(!a?.at||!Number.isFinite(Date.parse(a.at)))return '';
 const queued=a.state==='queued';
 if(!queued&&(!Number.isInteger(a.completed)||!Number.isInteger(a.attempted)))return '';
 const summary=queued?t('等待处理','Queued'):t('采用 ','Used ')+fmt(a.completed)+' / '+fmt(a.attempted);
 return `<details class="check-log reading-check"><summary>${ic('book',16)}${t('译题与导读校验','Title & note checks')}<span>${summary}</span>${ic('chevron',12)}</summary>
 <div class="check-detail"><p>${beijing(a.at)} UTC+8 · ${a.engine==='DeepSeek Flash'?'DeepSeek Flash':'Qwen3-4B'} · ${queued?t('已排队 '+fmt(a.queued)+' 条。',fmt(a.queued)+' records queued.'):
    t('本次核验 '+fmt(a.attempted)+' 条，采用了其中 '+fmt(a.completed)+' 条的译题或双语导读。','Of '+fmt(a.attempted)+' records checked, '+fmt(a.completed)+' received a translated title or bilingual note.')}</p>
 <p>${t('服务器使用 DeepSeek Flash，GitHub 任务可用 Qwen3-4B 补充。先发布题录，有公开摘要才生成导读。系统核对地名、时间、震级标度、数字、单位及部分方法术语，截断内容不发布。','The server uses DeepSeek Flash. GitHub can also run Qwen3-4B. Citations can appear before notes. Summaries require public abstracts. Automated checks cover place names, dates, magnitude scales, numbers, units and selected method terms. Truncated output is discarded.')}</p>
 ${qa?.checked?`<p class="reading-audit">${t('本版复查了 '+fmt(qa.checked)+' 条机器处理的题录。因地名冲突、复述标题或内容不完整，暂时隐藏 '+fmt(qa.hiddenTitles)+' 个译题、'+fmt(qa.hiddenGuides)+' 组导读。另有 '+fmt(qa.chineseOnly||0)+' 条仅保留中文导读。原题和 DOI 保留。','This release screened '+fmt(qa.checked)+' machine-processed records. Place conflicts, repetition or missing translations withheld '+fmt(qa.hiddenTitles)+' translated titles and '+fmt(qa.hiddenGuides)+' note pairs. An additional '+fmt(qa.chineseOnly||0)+' records retain Chinese notes only. Original titles and DOIs remain available.')} ${linkOut(repo+'/blob/main/tools/reading_guard.py',t('复查规则','Screening rules')+ic('upRight',12),'more')}</p>`:''}
 <p>${t('自动核验可能遗漏错误。引用数据和研究结论前请核对原文。','Checks can miss errors. Verify values and conclusions against the paper.')} ${linkOut(repo+'/blob/main/tools/notes.py',t('核验规则','Check rules')+ic('upRight',12),'more')}</p></div></details>`
}
function checkSummary(sourceNames){
 const sources=Object.entries(meta.sources);
 const warnings=sources.filter(([,s])=>s.status&&s.status!=='ok');
 const lastRotation=meta.sources.rotate;
 const trials=lastRotation?.queries||[];
 const good=sources.filter(([,s])=>s.status==='ok').length;
 return `<details class="check-log"><summary>${ic('list',16)}${t('本轮回查与异常说明','Recent queries and gaps')}<span>${good} / ${sources.length} ${t('正常','OK')}</span>${ic('chevron',12)}</summary>
 <div class="check-detail">
 ${trials.length?`<p>${t('本轮尝试的 Crossref 震例检索词','Targeted Crossref queries attempted')}</p>
 <div class="check-terms">${[...new Set(trials)].map(q=>`<code>${esc(q)}</code>`).join('')}</div>`:''}
 ${warnings.length?`<p>${t('以下来源未完整返回。已收录资料继续保留，后续轮次会再尝试。','These sources did not complete. Existing records are retained and later checks will retry.')}</p>
 <ul>${warnings.map(([k,s])=>`<li><b>${esc(english&&sourceNames[k]||s.name)}</b> · ${s.status==='deferred'?t('同一来源限流，本项顺延','Shared quota reached. Check deferred.'):[...new Set((s.errors||[]).map(issueText))].join(' / ')||t('部分请求未完成','Some requests failed')}</li>`).join('')}</ul>`:''}
 <p>${t('检索词仅用于专题回查。另按登记日期、来源期刊和预印本平台检查新记录。','These are supplementary searches. Regular checks also use registration dates, journal listings and preprint services.')}</p>
 </div></details>`;
}
function about(){
 const sections=[
 [t('重点期刊怎样收录？','How are core journals covered?'),
 t('GRL、EPSL 和 PNAS 按纸本与电子 ISSN 优先检查新登记的题录，再与 OpenAlex 核对。缺少摘要时按 DOI 向 OpenAIRE 补查，并核对原题。检索不要求题名必须带震名。只有能确认发震时间、地点或有原文依据的论文才计入相应震例。','GRL, EPSL and PNAS are checked by print and online ISSN and cross-checked with OpenAlex. Missing abstracts are sought by DOI and original title through OpenAIRE. Titles need not name an earthquake. Only verified associations contribute to event totals.'),
 t('“专题研究”单列震源物理、断层摩擦、慢滑、海啸等研究，包含实验、方法、区域研究及尚未确认震例的文章。文献检索和三刊 RSS 包括这些研究，震例页、震例订阅和震例周报保持独立。索引可能有延迟，缺少公开摘要时可能遗漏。','Subject studies include rupture physics, friction, slow slip, tsunami research and other work without a confirmed earthquake. Search and the three journal feeds include them. Event totals, event feeds and weekly editions remain separate. Delayed indexing and unavailable abstracts can leave gaps.')],
 [t('哪些地震收录在这里？','Event selection'),
 t('2000–2009 年收录全球任一接入地震目录达到 6.5 级的事件，较小地震需有论文或预印本佐证。2010 年起另收中国地震台网境内 4.5 级及以上事件、国际目录中识别为中国境内的 5 级及以上事件、显著地震和海啸来源地震。归并时核对发震时间、震中距离与震级，各机构数值分别保留。','Since 2000 we track global events reaching M6.5 in any included catalogue. Smaller events in 2000–2009 require a linked paper or preprint. From 2010 we also include domestic CENC events from M4.5, events in China from M5 in international catalogues, selected significant events and tsunami sources. We match origin times, epicentres and magnitudes and retain each agency solution.'),
 t('目录按发震时间倒序排列，日期以北京时间为主，检索也接受 UTC 日期。编号永久保留，新发现的震例顺延编号，包括后期补入的历史事件。海浪标志表示 NOAA 记录了可能或确定发生的伴生海啸。“海啸”筛选也包括有海啸研究的震例。','Events are ordered by origin time, with dates in UTC+8. UTC dates also work in search. IDs persist. Backfilled events receive the next ID. The wave symbol denotes a probable or definite NOAA tsunami. The Tsunamis filter also includes events with tsunami studies.')],
 [t('门槛以下的地震也能找到吗？','How do smaller events enter the index?'),
 t('系统保留部分尚未编号的台网记录，重点覆盖国内 4.0 级及以上、全球 5.0 级及以上地震。检出新的期刊论文或预印本时，会用题名中的地名、年份和震级回查这些记录。','For smaller events we retain a selection of unnumbered bulletin entries, mainly M4.0+ in China and M5.0+ worldwide. New articles and preprints are checked for location, year and magnitude.'),
 t('日期明确时还要对上具体日期。国外 5.5 级以下候选震例自动补录还需完整日期。仅有省份或国家名时不能单凭年份和震级入库。只有唯一匹配才分配震例编号，在震例资料中可打开最初的依据文献。','Dates must agree where stated. Smaller international candidates below M5.5 require an explicit date for automatic admission. A country or province, year and magnitude alone are insufficient. Only a unique match earns an ID, and the event page links to the supporting work.')],
 [t('怎样判断论文研究的是哪场地震？','Linking publications to events'),
 t('将中英文地名、断层与序列别名同题名和可用摘要比对，再核查年份、日期或震级等线索。地点过宽、年份不符或证据不足时暂缓关联。双震和比较研究可能同时出现在多个震例中。点击题名可查看具体依据。','The matcher compares multilingual place and sequence names with titles and available abstracts, then checks dates, years or magnitude. Ambiguous matches are held back. A doublet or a comparative paper can appear under multiple events. Open a title to see the evidence.'),
 t('震例页可按“关联依据”筛选。“按震名匹配”表示题名写出了地震名称，但缺少时间和震级。仅能定位到地区的部分线索另放在“跨库核查”，不计入统计和订阅。摘要关联的研究可能只用这场地震做对比。双震序列指两场地震共同的研究线索，部分论文未区分单次事件。点开题名可逐项核实。','Use Matched by to distinguish title and abstract matches. Event name only means a named earthquake without corroborating date or magnitude. Some regional leads are available under Cross-check and do not enter counts or feeds. An abstract may mention the event for comparison. Doublet labels mark sequence-level links where individual shocks may be unspecified.'),
 t('优先按 DOI 和明确版本关系合并。题名高度吻合、作者相符的预印本与正式版也可归为一项。合并后优先展示期刊版本，保留可追溯的预印本。方法标签可同时命中，多种方法的数量不能直接相加。','DOIs and explicit publication links are preferred. Matching titles and authors can link a preprint to its journal version. Each work counts once globally and retains its version history. Topic tags may overlap.')],
 [t('收录哪些研究方向？','Research scope'),
 t('文库聚焦地震与海啸的物理过程，包括震源破裂、地壳形变、地震波、余震、海啸传播及地质灾害。以临床诊疗、心理健康、社会影响或经济恢复为主的研究不予收录。','Coverage centres on earthquake and tsunami processes, including rupture, deformation, seismic waves, aftershocks, tsunami propagation and geological hazards. Clinical care, mental health, social impact and economic recovery are outside the collection.'),
 t('跨学科论文按研究对象筛选。例如，用公开视频反演海啸源的研究可纳入，分析灾后网络舆情的论文排除。证据不足的记录暂缓收录。','For interdisciplinary work, the research question matters. Videos used to reconstruct a tsunami source qualify. Studies of online opinion after a disaster do not. Inconclusive matches are held back.')+' '+linkOut(repo+'/blob/main/tools/scope_filter.py',t('学科筛选规则','Scope rules')+ic('upRight',13))],
 [t('哪些条目计入论文数？','What counts as a paper?'),
 t('“论文与预印本”只统计期刊论文和预印本。EGU 年会摘要归入会议资料。研究简报和数据集另列。引用时请核对版本、作者和 DOI。','Research counts include journals and preprints. EGU meeting abstracts are conference records. Reports and datasets are also separate. Check the version, authors and DOI before citing.'),
 t('发现来源明确标记的撤稿、撤回时，会排除相应版本。普通更正保留原论文。数据库标记可能延迟，请以出版者页面为准。','We exclude versions identified as withdrawn or retracted by the sources we check. A correction alone does not remove a paper. Metadata may lag. Check the publisher for current status.')],
 [t('新发表和新收录有何区别？','Publication dates and discovery'),
 t('首页“最新发表”按发表日期列出最多 24 篇已关联震例的论文和预印本，聚焦震源、海啸、大地测量、地震波和余震。只有登记或发现日期的条目不进入这个列表。文献检索可按最近收录排序，包含早期发表、近期补录的论文及新版本。','The homepage shows up to 24 event-linked papers and preprints by publication date on sources, tsunamis, geodesy, waveforms and aftershocks. Records with only a registration or discovery date are excluded. Sort by recently added to find backfilled older works and new versions.'),
 t('公开数据库对中文期刊、在线优先文章和预印本的收录时间不一。未命中可能源于索引滞后、摘要缺失、地名差异或证据不足。知网、万方等受限库未做全库抓取。','Coverage varies by index, especially for Chinese journals, early access and preprints. Missing abstracts, naming differences, index delays and uncertain matches can leave gaps. Subscription databases such as CNKI and Wanfang are not comprehensively indexed.')],
 [t('如何阅读双语导读？','Reading bilingual notes'),
 t('带有 AI 标识的导读由 DeepSeek Flash 或 Qwen3 根据公开摘要生成，尽量区分实际观测、反演结果、模拟和作者推断。缺少摘要时可以有译题，但不会仅凭题名生成研究结论。模型可能误译或遗漏条件，正式引用、使用震源参数和数值前请阅读原文。','AI notes use DeepSeek Flash or Qwen3 with available abstracts, distinguishing observations, inversions, simulations and interpretations. Titles may be translated without an abstract. Research conclusions require source evidence. Check all details against the source before citation or reuse.')],
 [t('还没有收录的地震怎么办？','Suggest an event'),
 t('先切换到「全部」再用日期或不同地名检索。仍然找不到时，可从上方的「补充文献与纠错」提交机构震例页和地名，或附一篇相关论文的 DOI。','Search All events by date and local names. Use Suggest a correction to send a catalogue link, location or related DOI if a case is missing.'),
 t('维护者可在 GitHub 的运行记录中选择 Run workflow，填写震例编号或 USGS 事件页。核实后会加入重点回查，和浏览器里的个人关注分开。','Maintainers can enter a catalogue ID or USGS event link in Run workflow. Verified requests join priority searches. Browser bookmarks stay on your device.')],
 [t('USGS 速报与目录有什么区别？','How do USGS reports differ from the catalogue?'),
 t('首页突出显示最近的 M ≥ 6.5 强震。USGS 速报可选近 24 小时、7 天或 30 天，显示 M ≥ 4.5 的地震。页面在前台时，三个时段分别约每 1、2、5 分钟更新。打开节省流量选项时，切到速报栏才会请求。站内搜索、关注、浏览位置和登录信息不会随请求发送。USGS 的自动解可能修订，震级、时间及震中以原始记录为准。','The homepage highlights the latest M6.5+ event. The visible USGS M4.5+ feed offers 24 hours, 7 days or 30 days and checks about every 1, 2 or 5 minutes respectively. With data saver enabled, the feed starts when selected. Requests omit credentials, referrers, searches and bookmarks. USGS may revise its solutions.'),
 t('速报只按机构编号链接震例，暂未匹配的条目直接打开 USGS 原页。文献检索和目录更新有独立的核查流程，页面不提供地震预警。','An exact agency identifier links reports to the catalogue. Other reports lead to USGS. Papers and catalogue records have a separate review process. This site does not provide early warning.')],
 [t('怎样持续追踪？','Keeping up with new work'),
 t('独立服务器约每 3 分钟检查台网速报，每 5 分钟快查重点来源，约每 30 分钟综合检索论文、预印本、数据集和研究报告。每轮成功的综合检索都会公开记录，零新增也会显示。GitHub Actions 在另一条网络上补查，每天另查 NOAA 目录并轮换复核历史期刊。调度和上游入库都可能延迟。单个来源异常时保留上次已收录数据。页面在前台时约每分钟检查一次网站发布版本，切回页面或网络恢复时也会检查。停留在首页顶部时自动同步目录，检索或阅读中会提示载入新版。','An independent server checks bulletins about every 3 minutes and priority sources every 5 minutes. Full searches run about every 30 minutes. Each successful search is logged, even if nothing was added. GitHub Actions provides a separate network path, daily NOAA checks and rotating issue reviews. Schedules and indexing can be delayed. Existing records are retained if a source fails. Foreground tabs check for new releases about once a minute, on returning to the tab and on reconnecting. The idle homepage updates automatically. Searches and reading notes keep their position.'),
 t('点击书签即可在这台设备的“我的关注”集中查看。已关注的震例还能一次导出为 OPML 订阅清单。震例页和页脚保留 RSS 地址，可添加到阅读器。无需登录，关注保存在当前浏览器，清理前可先导出。','Use the bookmark to follow events or save papers locally. Export followed event feeds as an OPML file. Add an event, topic or global RSS feed to your reader for automatic updates. No login is needed. Export your list before clearing browser storage.')]
 ];
 const statuses={ok:t('正常','OK'),deferred:t('已顺延','Deferred'),partial:t('部分可用','Partial'),failed:t('未完成','Failed'),error:t('未完成','Failed')};
 const names={nglOffsets:'NGL · GNSS earthquake observations',gsi:'GSI · Geodetic releases',aria:'NASA JPL · ARIA response archive',coseis:'NASA JPL · COSEIS satellite data',esm:'INGV / ORFEUS · Strong-motion stations',nied:'Japan NIED · Source inversions',nzslip:'GeoNet · Finite rupture models',pmel:'NOAA PMEL · Tsunami reports',dart:'NOAA NCEI · Sea level series',repositories:'DataCite · Research data',finite:'USGS · Finite faults',comet:'COMET · LiCSAR',geoscope:'IPGP · GEOSCOPE',ngl:'NGL · GNSS series',runups:'NOAA · tsunami observations',gcmt:'Global CMT · CMTSOLUTION',gfz:'GFZ · GEOFON',isc:'ISC · Event Bibliography',iscdoi:'ISC × Crossref · DOI',isccn:'ISC × DOI · Chinese journals',europe:'Europe PMC · journal abstracts',openaire:'OpenAIRE · journal abstracts',venues:'Crossref · journal tables of contents by ISSN',dzyj:'Journal of Seismological Research',castpg:'Progress in Geophysics · CAST',castch:'Acta Geodaetica et Cartographica Sinica · CAST',hep:'China Earthquake Engineering Journal',wee:'World Earthquake Engineering',nldz:'Inland Earthquake',egujournals:'EGUsphere · 4 Copernicus journals',eadirect:'EarthArXiv · preprints and revisions',igp:'Institute of Geophysics, CEA',gec:'Geophysical Exploration Center, CEA',thematic:'Earthquake & tsunami topics · OpenAlex',geoatom:'arXiv · Geophysics announcements',iem:'Institute of Engineering Mechanics, CEA',zg:'Earthquake Research in China (Chinese edition)',pku:'Geophysics & Earthquake Source Research',cenc:'CENC',nedc:'NEDC · China bulletins',domestic:'Chinese journals · OpenAlex',core:'Geophysics journals · OpenAlex',waves:'NOAA Tsunamis',significant:'NOAA Earthquakes',cr:'Crossref',earth:'EarthArXiv · Crossref',whu:'Geomatics and Information Science of Wuhan University',dd:'Seismology and Geology',dz:'Earthquake',ief:'Institute of Earthquake Forecasting, CEA',rotate:'Crossref · targeted search'};
 $('#main').innerHTML=`<section class="sublead"><div class="wrap"><div class="eyebrow">${ic('layers',24)}</div><h1>${t('收录说明','Sources & methods')}</h1>
 <div class="about-credit"><p>${t('按震例组织公开科研资料，保留原始引用、目录差异和更新记录。','An event-based index of public research with source links, agency solutions and updates.')}</p>${authorHome()}</div></div></section>
 <div class="wrap methods"><div class="facts">${[[meta.events,t('震例','Events')],[meta.covered,t('已关联研究的震例','With records')],[meta.records,t('合并后条目','Unique records')],[meta.notes,t('双语导读','Bilingual notes')]].map(([n,s])=>`<div><strong>${fmt(n)}</strong><span>${s}</span></div>`).join('')}</div>
 <div class="prose">${sections.map(([s,...ps])=>`<section><h2>${s}</h2>${ps.map(p=>`<p>${p}</p>`).join('')}</section>`).join('')}
 ${journals.about()}
 <div class="actions"><button class="primary-button" data-act="rss">${ic('rss')} RSS</button> ${linkOut(repo+'/issues/new/choose',t('补充文献与纠错','Suggest a correction')+ic('upRight'),'line')}</div></div>
 <section class="checks" id="checks"><div class="ttl"><h2>${t('数据源状态','Source status')}</h2>${linkOut(repo+'/actions/workflows/site.yml',t('运行记录','Runs')+ic('upRight',14),'more')}</div>
 ${probeReport()}
 ${originHistory()}${runHistory()}${historyChecks()}${regionalChecks()}${journalChecks()}${journalCoverage()}${archiveNote()}${readingChecks()}${checkSummary(names)}
 <div class="check-row check-label"><span>${t('来源','Source')}</span><span>${t('状态','Status')}</span><span>${t('最近尝试','Attempted')}</span><span>${t('最近成功','Successful')}</span></div>
 ${Object.entries(meta.sources).map(([k,a])=>`<div class="check-row">${linkOut(a.url,esc(english&&names[k]||a.name)+ic('upRight',12))}<span class="s-${a.status==='ok'?'ok':'warn'}">${statuses[a.status]||t('待检查','Pending')}</span><time>${beijing(a.checked).slice(5)||'—'}</time><time>${beijing(a.success).slice(5)||'—'}</time></div>`).join('')}
 <p class="hint">${t('地形数据','Topography')} · ${linkOut('https://www.generic-mapping-tools.org/remote-datasets/earth-relief.html','GMT Earth Relief / SRTM15+ 6′ · 1′')} · ${linkOut('https://github.com/DOI-USGS/neic-finitefault/blob/main/pb2002_boundaries.gmt','PB2002')} · ${linkOut('https://doi.org/10.1029/2001GC000252','P. Bird (2003)')} / C. Heine · ${linkOut('https://creativecommons.org/licenses/by/4.0/','CC BY 4.0')} · ${t('板块边界为全球尺度模型，不能用来定位具体发震断层。圆点仅表示目录震中位置。本站用于文献研究，不提供地震预警。','The global plate model does not resolve individual faults. Symbols show catalogue epicentres. For research use. No early warning service.')}</p></section></div>`
}
function inShelf(p){
 if(mode==='updates')return p.events.some(i=>saves.has(i));
 return familyIds(p).some(k=>savedPapers.has(k))
}
function refresh(){
 if(tab==='home')renderEventDirectory();
 if(tab==='event'&&evPapers.length){
  filterPanel(evPapers);
  for(const node of $$('.breakdown button'))node.setAttribute('aria-pressed',String(method===node.dataset.value))
 }
 if(tab==='shelf'&&mode==='list')renderShelf();
 else if(tab==='shelf'&&(ready||shelfRows))filterPanel((ready?allRows:shelfRows).filter(inShelf));
 else if(tab==='library'){
   if(limitedTo!==null&&limitedTo!==subsetKey()){
    limitedTo=null;ready=false;allRows=[];paperMap.clear();
    loadView(false,++loadSequence)
   }
   if(ready)filterPanel(allRows);else showPreview()
 }
 setQuery();
}
function reset(){
 search=region=method=term=year=mag=sort=category=linkType=shared=journal=cas=jcr=repository='';pageNo=1;filtersOpen=false;
 if($('#q'))$('#q').value='';
}
function scrollToList(){
 const el=$('#catalog');if(!el)return;
 el.scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});
}
function download(filename,text,mime='text/plain'){
 const url=URL.createObjectURL(new Blob([text],{type:mime+';charset=utf-8'}));
 const a=document.createElement('a');a.href=url;a.download=filename;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),6000)
}
async function copy(text,message=t('已复制','Copied')){
 try{await navigator.clipboard.writeText(text)}
 catch{
  const area=document.createElement('textarea');area.value=text;area.className='copyarea';
  ($('#modal').open?$('#modal'):document.body).append(area);area.select();let yes=false;
  try{yes=document.execCommand('copy')}catch{}area.remove();
  if(!yes){window.prompt(t('请手动复制','Copy this text'),text);return}
 }
 notify(message);
}
function toggleSave(node){
 const paper=node.dataset.act==='save',k=paper?node.dataset.key:Number(node.dataset.key);
 const set=paper?savedPapers:saves;
 const p=paper&&(paperMap.get(k)||findWork(evPapers,k));
 let keys=p?familyIds(p):[k];
 const prev=keys.some(id=>set.has(id));
 if(prev)keys.forEach(id=>set.delete(id));else set.add(k);
 if(!paper){
    if(prev)checkedResearch.delete(k);else if(byId.has(k))checkedResearch.set(k,snapshotOf(byId.get(k)));
    rememberResearch();
    if(active===k&&$('#changes'))$('#changes').innerHTML=deltaBar(current);
    if(prev)node.closest('.event-row')?.querySelector('.unseen-tag')?.remove();
 }
 if(!storage.set(paper?'articles':'stars',[...set])){notify(t('浏览器未允许保存，请导出当前关注','Storage unavailable. Export your list.'))}
 else notify(paper?(prev?t('已取消收藏','Removed from saved'):t('已收藏文献','Paper saved')):(prev?t('已取消关注','Unfollowed'):t('已加入我的关注','Following event')));
 header();
 for(const el of $$('button[data-act="'+node.dataset.act+'"]')){
  if(el.dataset.key!==String(k)&&!(paper&&keys.includes(el.dataset.key)))continue;
  if(el.classList.contains('primary-button')){
   el.setAttribute('aria-pressed',String(!prev));el.classList.toggle('followed',!prev);
   el.innerHTML=ic(prev?'bookmark':'check')+(prev?t('关注震例','Follow'):t('已关注','Following'));
  }else{
    const wasFocused=el===document.activeElement;
    const next=document.createElement('template');next.innerHTML=star(k,paper);
    const replacement=next.content.firstElementChild;el.replaceWith(replacement);
    if(wasFocused)replacement.focus({preventScroll:true})
  }
 }
 if(tab==='shelf')refresh();
}
async function restore(file){
 try{
  if(!file||file.size>2000000)throw Error();
  const data=JSON.parse(await file.text());
  if(!Array.isArray(data.stars)||!Array.isArray(data.articles)||data.source!=='QuakeAtlas')throw Error();
  for(const id of data.stars)if(Number.isInteger(id)&&byId.has(meta.redirects?.[id]||id))saves.add(meta.redirects?.[id]||id);
  for(const id of data.articles)if(typeof id==='string'&&id.length>1&&id.length<400)savedPapers.add(correctedId(id));
  initResearch();
  if(ready)reconcile(allRows);
  const success=storage.set('stars',[...saves])&&storage.set('articles',[...savedPapers]);
  notify(!success?t('无法写入浏览器','Storage unavailable'):t('关注已合并','Lists merged'));header();await library(true)
 }catch{notify(t('请选择正确的 QuakeAtlas 导出文件','Choose a QuakeAtlas export file'))}
}
const clean=s=>String(s||'').replace(/\s+/g,' ').trim();
function ris(p){
 const type=({article:'JOUR',conference:'CONF',preprint:'UNPB',data:'DATA',report:'RPRT'})[p.kind]||'GEN';
 const fields=[['TY',type],['TI',p.title],...p.authors.map(a=>['AU',a]),['T2',p.journal],['PY',p.date.slice(0,4)],['DA',p.date.replaceAll('-','/')],['DO',p.id.startsWith('10.')?p.id:''],['UR',ext(p)],...p.tags.map(k=>['KW',topics[k]])];
 return fields.filter(([,v])=>v).map(([k,v])=>k+'  - '+clean(v)).join('\r\n')+'\r\nER  - \r\n'
}
function bib(p){
 const kind=({article:'article',conference:'inproceedings',report:'techreport'})[p.kind]||'misc';
 const fields={title:p.title,author:p.authors.join(' and '),[p.kind==='conference'?'booktitle':p.kind==='report'?'institution':'journal']:p.journal,year:p.date.slice(0,4),doi:p.id.startsWith('10.')?p.id:'',url:ext(p)};
 const safe=v=>clean(v).replace(/[{}\\]/g,'').replace(/[%#&_$]/g,'\\$&');
 return '@'+kind+'{QA'+p.id.replace(/[^a-z0-9]/gi,'')+',\n'+Object.entries(fields).filter(([,v])=>v).map(([k,v])=>'  '+k+' = {' +safe(v)+'}').join(',\n')+'\n}\n'
}

let tick;
function closeDialog(){
 if(history.state?.paper||history.state?.comparison&&modal.classList.contains('pair-modal'))history.back();
 else{
    // The native close event can be dispatched on the next animation frame.
    // A reload or copy immediately after dismissing a shared link must keep
    // the search context without reopening the paper.
    if(modal.classList.contains('reading'))clearPaperQuery();
    modal.close()
 }
}
function runSearch(submit=false){
 clearTimeout(tick);
 if(!$('#q'))return;
 search=$('#q').value.trim();pageNo=1;
 if(tab==='home')scope=search?'all':'focus';
 if(submit&&tab==='home'&&search&&(!eventRows().length||compileSearch(search).research)){
  navigate(base(paths.library+'&q='+enc(search)));return
 }
 refresh();if(submit)scrollToList()
}
document.addEventListener('input',e=>{
 if(e.target.id!=='q'||e.isComposing)return;
 if(waiting){++attempt;transition(false)}
 clearTimeout(tick);tick=setTimeout(runSearch,tab==='home'?90:210);
});
document.addEventListener('compositionend',e=>{if(e.target.id==='q')runSearch()});
document.addEventListener('keydown',e=>{
 if(e.key==='Enter'&&e.target.id==='q'&&!e.isComposing){e.preventDefault();runSearch(true)}
 if(e.key==='/'&&!e.ctrlKey&&!e.metaKey&&!e.altKey&&!$('#modal').open&&!e.target.closest('input,select,textarea,[contenteditable="true"]')){
  if($('#q')){e.preventDefault();$('#q').focus()}
 }
});
document.addEventListener('change',e=>{
 const el=e.target,k=el.id,s=el.value;
 if(k==='quick-order'){
   quickMode=s;selectedId=0;quickReturn=null;quickEvents();setQuery();return
 }
 if(k==='import'&&el.files?.[0]){restore(el.files[0]);return}
 if(k==='repository')repository=s;else if(k==='shared')shared=s;else if(k==='evidence')linkType=s;else if(k==='term')term=s;else if(k==='region')region=s;else if(k==='mag')mag=s;else if(k==='year')year=s;
 else if(k==='method')method=s;else if(k==='sort')sort=s;else return;
 pageNo=1;refresh();$('#'+k)?.focus({preventScroll:true});
});
document.addEventListener('click',async evt=>{
 const node=evt.target.closest('[data-act]');
 if(!node||node.disabled)return;
 if(waiting){++attempt;transition(false)}
 if(node.tagName==='A'&&(evt.ctrlKey||evt.metaKey||evt.shiftKey||evt.altKey))return;
 evt.preventDefault();
 const {act,page,key,link,value}=node.dataset,p=activePaper;
 if(act==='retry'){location.reload();return}
 if(act==='return-directory'){
   if(history.state?.atlasEntry===entry)history.back();
   else navigate(node.href);
   return
 }
 if(act==='back-to-row'){
   const a=$('.ev-link[data-id="'+selectedId+'"]');
   if(a){a.focus({preventScroll:true});scrollTo({top:quickReturn?.y||0,behavior:reduce.matches?'instant':'smooth'})}
   else scrollToList();
   return
 }
 if(act==='slide'){scrollReel(Number(node.dataset.dir));return}
 if(act==='locate'){locateOnGlobe(node);return}
 if(act==='quick-help'){quickHelp();return}
 if(act==='quick'){
   if(quickMin!==+value){quickMin=+value;selectedId=0;quickReturn=null;quickEvents();setQuery()}
   return
 }
 if(act==='journals'){openJournals();return}
 if(act==='skip-metrics'){if(['impact','cas','jcr'].includes(sort))sort='';applyJournal(journal);return}
 if(act==='journal-name'){applyJournal(key);return}
 if(act==='clear-journal'){applyJournal('');return}
 if(act==='journal-info'){journals.info(key);return}
 if(act==='note-view'){setNoteView(value);return}
 if(act==='note-ranks'){
   const panel=$('#journal-detail');
   if(panel){panel.open=true;panel.querySelector('summary').focus();panel.scrollIntoView({block:'nearest'})}
   return
 }
 if(act==='lang'){
  const u=new URL(location.href),key=english?'zh':'en';
  if(storage.set('lang',key))u.searchParams.delete('lang');else u.searchParams.set('lang',key);
  navigate(u.href,{replace:true,lang:key});return
 }
 if(act==='submit'){runSearch(true);return}
 if(act==='study-scope'&&tab==='library'&&['','linked','subject'].includes(value)){
  linkType=value;pageNo=1;refresh();
  $('.scope-strip [aria-pressed=true]')?.focus({preventScroll:true});return
 }
 if(act==='filters'){
  filtersOpen=!filtersOpen;node.setAttribute('aria-expanded',String(filtersOpen));
  $('#techniques').classList.toggle('show',filtersOpen);return
 }
 if(act==='live-retry'){fetchLive(true);return}
 if(act==='changes'||act==='wire-period'||act==='open-wire'){
   const open=act==='open-wire';
   if(act==='wire-period'&&[1,7,30].includes(+value))liveDays=+value;
   showLive=open||act==='wire-period'||value==='live';
   showLatest();
   if(showLive)fetchLive(wireState(liveDays).error);
   const target=act==='wire-period'?'wire-period':'changes';
   $('[data-act="'+target+'"][aria-pressed="true"]')?.focus({preventScroll:true});
   if(open)$('#latest').scrollIntoView({block:'start',behavior:reduce.matches?'instant':'smooth'});
   return
 }
 if(act==='weekly-copy'){await copy(weeklyCopy);return}
 if(act==='weekly-link'){await copy(weeklyURL);return}
 if(act==='rss'){rssDialog();return}
 if(act==='map'){worldMap();return}
 if(act==='map-share'&&mapView){
   const state=mapView.state(),path=window.QuakeMap.viewLink(state);
   const note=state.mode==='list'?t('已复制地图链接，未包含目录筛选。','Map link copied without catalogue filters.'):t('已复制地图链接','Map link copied');
   await copy(base(path+(english?'&lang=en':'')),note);return
 }
 if(act==='pair'){openPair();return}
 if(act==='cross'&&active){crossLookup();return}
 if(act==='paper'){await showWork(key);return}
 if(act==='close'){closeDialog();return}
 if(act==='reviewed'&&active&&saves.has(active)){
    checkedResearch.set(active,snapshotOf(current));rememberResearch();header();
    $('#changes').innerHTML='';notify(t('已标记，下次文献变动会再次提示','Reviewed. Future changes will be flagged.'));return
 }
 if(act==='save'||act==='follow'){toggleSave(node);return}
 if(act==='share'||act==='copy'){await copy(link);return}
 if(['opml','paper-feeds','recent-feeds'].includes(act)){exportSubscriptions(act);return}
 if(act==='export'){download('QuakeAtlas.json',JSON.stringify({source:'QuakeAtlas',version:1,stars:[...saves],articles:[...savedPapers]},null,2),'application/json');return}
 if(act==='import'){$('#import')?.click();return}
 if(act==='overview'){overview();return}
 if(act==='breakout'){breakout(node);return}
 if(act==='broaden'){
   reset();$('#q').value=value;runSearch();scrollToList();return
 }
 if(act==='only-title'){
   const title=compileSearch(search).journal?.title;if(!title)return;
   search='';$('#q').value='';applyJournal(title);return
 }
 if(act==='remove-word'){
   const input=$('#q');if(!input)return;
   input.value=compileSearch(search).words.filter((_,i)=>i!==Number(node.dataset.index)).join(' ');
   runSearch();input.focus({preventScroll:true});return
 }
 if(act==='clearShared'){shared='';pageNo=1;refresh();return}
 if(act==='filterLink'){
   setQuery();
   const u=new URL(location.href);
   u.searchParams.delete('paper');u.searchParams.delete('page');u.hash='catalog';
   await copy(u.href);return
 }
 if(act==='studyLink'){await copy(eventURL(current.i)+'#overview');return}
 if(act==='shareText'){
   const e=current;
   const names=Object.keys(e.g).filter(k=>k!=='other').sort((a,b)=>e.g[b]-e.g[a]).slice(0,4).map(k=>topics[k]);
   const first=`${e.d}  ${label(e)}  ${e.mt} ${f1(e.m)}`;
   const line=english?`${fmt(e.k.article)} journal articles, ${fmt(e.k.preprint)} standalone preprints, ${fmt(e.n-paperCount(e))} other records`:`已收录期刊论文 ${fmt(e.k.article)} 篇，独立预印本 ${fmt(e.k.preprint)} 篇，其他资料 ${fmt(e.n-paperCount(e))} 份`;
   await copy([first,line,names.join(' · '),'QuakeAtlas  '+eventURL(e.i)].filter(Boolean).join('\n'));return
 }
 if(act==='inventory'&&current)return inventoryView.open(evInfo,meta,value,label(current)+' · '+current.mt+' '+f1(current.m));
 if(act==='archive')return observations.open(node,value,evInfo);
 if(act==='scene-copy'){await copy(value);return}
 if(act==='risall'){
  const list=paperRows(tab==='library'?allRows:evPapers);if(!list.length){notify(t('无可导出条目','Nothing to export'));return}
  download([current?abbr(current.i):'QuakeAtlas',shared?(+shared?abbr(shared):shared):'',journal,cas?'CAS'+cas:'',jcr?'Q'+jcr:'',method,term,year].filter(Boolean).join('_').replace(/[^a-zA-Z0-9_-]+/g,'-').slice(0,102)+'.ris',list.map(ris).join('\r\n'),'application/x-research-info-systems');return
 }
 if(p){
  if(act==='doi')await copy(p.id);
  if(act==='cite')await copy([p.authors.join(', '),'('+p.date.slice(0,4)+').',p.title+'.',p.journal+'.',ext(p)].filter(Boolean).join(' '));
  if(act==='ris')download('QuakeAtlas.ris',ris(p),'application/x-research-info-systems');
  if(act==='bib')download('QuakeAtlas.bib',bib(p),'application/x-bibtex');
  return
 }
 pageNo=1;
 if(act==='mode'){reset();mode=value;if(mode==='updates')sort='added';setQuery();await library(true);$('[data-act="mode"][aria-pressed="true"]')?.focus({preventScroll:true});return}
 if(act==='reset'){reset();if(tab==='home')scope='focus'}
 else if(act==='scope')scope=value;
 else if(act==='method')method=method===value?'':value;
 else if(act==='kind'){
    if(category!==value)repository='';
    category=value;
    if(category!=='article')journal=cas=jcr='';
    if((sort==='latest'&&category)||(category&&!['article','research'].includes(category)&&D.journalSorts.has(sort)))sort='';
 }
 else if(act==='page')pageNo=Number(page);
 else return;
 refresh();
 if(['kind','scope'].includes(act))$('[data-act="'+act+'"][aria-pressed="true"]')?.focus({preventScroll:true});
 if(['page','method','reset'].includes(act)){
   const first=$('#results :is(.ev-link,h3 a)')||$('#edits button')||$('#q');
   first?.focus({preventScroll:true});scrollToList();
 }
});
const modal=$('#modal');
modal.addEventListener('click',ev=>{if(ev.target===modal)closeDialog()});
modal.addEventListener('cancel',ev=>{ev.preventDefault();closeDialog()});
modal.addEventListener('close',finishDialog);
// A transition prepares only the data the destination needs. Keep the old
// content (including focus and scroll position) until the new view can paint.
const visits=new Map(),directories=new Map();
let entry=1,nextEntry=1,view=0,attempt=0,opening=0,waiting=false,progressTimer;
let rankRequest,mainKey='',warmTimer;
const pageKeyOf=url=>{
 const u=new URL(url);
 u.hash='';u.searchParams.delete('paper');u.searchParams.delete('pair');
 return u.href
};
function rememberPage(){
 const pair=modal.open&&modal.classList.contains('pair-modal')?{
   expanded:!!$('.pair-all[aria-expanded=true]'),scroll:modal.scrollTop,
   href:document.activeElement?.closest('a')?.href
 }:null;
 visits.set(entry,{y:scrollY,pair,map:mapView?.state(),row:quickReturn,live:showLive,period:liveDays,listTop:$('#catalog .result-list')?.scrollTop,newsTop:$('#latest .news-window')?.scrollTop,offset:$('#quick-events')?.scrollLeft,href:document.activeElement?.closest('a')?.href});
 if(visits.size>60){const oldest=visits.keys().next().value;directories.delete(oldest);visits.delete(oldest)}
}
function samePlace(url){return pageKeyOf(url)===mainKey}
function updateLinks(){
 const url=active?eventURL(active):tab==='weekly'?base('weekly/'):base(paths[tab]);
 const title=tab==='home'?t('震例文库 · QuakeAtlas | 地震与海啸文献检索','QuakeAtlas | Earthquake & tsunami research'):
   ($('h1')?.textContent||'QuakeAtlas').trim().replace(/\s+/g,' ')+' · QuakeAtlas';
 document.title=title;
 $('link[rel=canonical]').href=url;
 $('meta[property="og:url"]').content=url;
 $('meta[property="og:title"]').content=title;
 const feed=$('link[rel=alternate]');
 feed.href=active?eventURL(active)+'feed.xml':base(tab==='weekly'?'recent.xml':'feed.xml');
 $$('link[rel=alternate]').slice(1).forEach(node=>node.remove());
 if(active){
  const papers=feed.cloneNode();papers.href=eventURL(active)+'papers.xml';
  papers.title=t('QuakeAtlas · 本震例 · 论文与预印本','QuakeAtlas · Papers & preprints');
  feed.after(papers)
 }
}
function transition(on){
 waiting=on;
 clearTimeout(progressTimer);
 if(on)progressTimer=setTimeout(()=>document.documentElement.classList.add('switching'),150);
 else document.documentElement.classList.remove('switching')
}
function discardIndex(){
 localFiles.clear();stored.clear();previewData=null;previewRequest=null;
 allRows=[];paperMap.clear();ready=false;limitedTo=loading=null;fetchError=false;
 ++loadSequence;
}
function leave(){
 disposeMap();
 ++loadSequence;++view;++opening;
 clearTimeout(tick);clearTimeout(quickTimer);clearTimeout(warmTimer);clearTimeout(liveTimer);
 cancelFlight?.();cancelFlight=null;
 const reel=$('#quick-events');
 clearTimeout(reel?.snapTimer);reel?.sizeObserver?.disconnect();
 if(modal.open)modal.close();
 document.documentElement.classList.remove('locked');
 focusBefore=activePaper=null;
 if($('#toast'))document.body.append($('#toast'));
 $('#toast').classList.remove('on');
 current=evInfo=shelfRows=null;
 evPapers=[];extraNames=[];verificationLeads=[];pickerRows=[];
 hiddenTopics=false;
 if(limitedTo!==null){
   allRows=[];limitedTo=null;ready=false;
 }
 if(!ready)paperMap.clear();
 fetchError=false
}
function previewIndex(){
 return read('library-preview.json').catch(()=>null)
}
function prepare(dest,url){
 if(dest.tab==='event')return eventFiles(dest.active);
 if(dest.tab==='weekly')return weekFiles(url.searchParams);
 if(dest.tab==='library'&&!ready&&!previewData)return previewIndex();
 return null
}
function linkTarget(e){
 if(e.defaultPrevented||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
 const a=e.target.closest?.('a[href]');
 if(!a||a.hasAttribute('download')||a.hasAttribute('data-act')||
    a.hasAttribute('target')||a.getAttribute('href').startsWith('#'))return;
 const url=new URL(a.href),dest=route(url);
 if(!dest||dest.active&&!byId.has(dest.active))return;
 if(url.hash&&url.hash!==location.hash&&samePlace(url)&&!modal.open)return;
 return {url,dest,a}
}
function warm(e){
 if(!meta.at||navigator.connection?.saveData||e.pointerType==='touch')return;
 const target=linkTarget(e);if(!target||target.a.contains(e.relatedTarget))return;
 const {a,dest,url}=target;
 if(dest.active&&byId.get(dest.active).n>75)return;
 clearTimeout(warmTimer);
 warmTimer=setTimeout(()=>{
    if(a.isConnected&&(a.matches(':hover')||a.matches(':focus-visible')))
      Promise.resolve(prepare(dest,url)).catch(()=>{})
 },100)
}
document.addEventListener('pointerover',warm,{passive:true});
document.addEventListener('focusin',warm);
document.addEventListener('click',e=>{
 if(e.button!==0||!meta.at)return;
 const target=linkTarget(e);if(!target)return;
 e.preventDefault();navigate(target.url)
});
async function navigate(href,{initial=false,pop=false,replace=false,lang='',state=null}={}){
 const url=new URL(href,root),dest=route(url);
 if(!dest||dest.active&&!byId.has(dest.active)){
   if(initial)throw Error('Unknown route');
   location.assign(url.href);return
 }
 const token=++attempt;
 const back=pop?visits.get(state?.atlasEntry):replace?{y:scrollY,live:showLive,period:liveDays,listTop:$('#catalog .result-list')?.scrollTop,newsTop:$('#latest .news-window')?.scrollTop}:null;
 if(!initial&&!pop&&!replace&&url.href===location.href&&!modal.open){
   transition(false);
   const node=url.hash&&document.getElementById(url.hash.slice(1));
   if(url.hash==='#coverage'&&node)jumpCoverage();else if(node)node.scrollIntoView();else scrollTo(0,0);
   return
 }
 transition(true);
 let files;
 try{
   // A search form and cached matches are useful immediately, even on slow
   // connections. The directory arrives independently of the large index.
   if(dest.tab==='library'&&(!ready||limitedTo!==null)){
     previewRequest=previewData?Promise.resolve(previewData):previewRequest||previewIndex();
   }
   const data=dest.tab==='library'?null:prepare(dest,url);
   [files]=await Promise.all([data,dest.tab==='home'?null:rankRequest]);
 }catch(error){
   if(token!==attempt)return;
   transition(false);
   if(initial)throw error;
   if(pop){failure(error);return}
   notify(t('暂时无法打开，已保留当前页。请稍后重试。','Could not open this page. Please try again.'));
   return
 }
 if(token!==attempt)return;
 const directory=tab==='home'&&dest.active&&!pop&&!replace&&!initial&&!modal.open?location.href:null;
 if(!initial)rememberPage();
 leave();
 const mine=view;
 if(!replace)entry=initial?1:pop&&state?.atlasEntry?state.atlasEntry:++nextEntry;
 if(directory)directories.set(entry,directory);
 if(pop||initial||replace)history.replaceState({...history.state,atlasEntry:entry},'',url);
 else history.pushState({atlasEntry:entry},'',url);
 mainKey=pageKeyOf(url);tab=dest.tab;active=dest.active;query=url.searchParams;
 const language=lang||query.get('lang')||(english?'en':'zh');
 if(english!==(language==='en')){
   english=language==='en';
   topics=Object.fromEntries(meta.topics.map(([k,z,e])=>[k,t(z,e)]))
 }
 document.documentElement.lang=english?'en':'zh-CN';
 restoreQuery();quickMin=query.get('quick')==='7'?7:6.5;
 quickMode=query.get('focus')==='recent'?'recent':'research';
 selectedId=tab==='home'&&byId.has(+query.get('locate'))?+query.get('locate'):0;
 quickReturn=back?.row||null;holdPreview=0;
 liveDays=[1,7,30].includes(back?.period)?back.period:1;
 showLive=tab==='home'&&!!back?.live;
 header();
 let complete;
 if(tab==='home'){
    home();
    if(back?.offset)$('#quick-events').scrollLeft=back.offset;
    if(!recentRows.length)read('recent.json').then(rows=>{
      if(view===mine){recentRows=rows;showLatest()}
    }).catch(()=>{
      if(view===mine)$('#latest')?.insertAdjacentHTML('beforeend',`<p class="caption">${t('动态暂时无法载入','Updates unavailable')} <button data-act="retry">${t('重试','Retry')}</button></p>`)
    });
    if(!journals.available)rankRequest.then(()=>{if(view===mine&&recentRows.length)showLatest()});
 }else if(tab==='event')detail(files);
 else if(tab==='weekly')week(files);
 else if(tab==='about')about();
 else complete=library(tab==='shelf');
 tidyMaps();updateLinks();transition(false);
 if(!initial&&!back&&!modal.open){
    $('#main').focus({preventScroll:true});
    if(!url.hash)scrollTo(0,0)
 }
 if(complete)await complete;
 if(mine!==view)return;
 if(tab==='library'&&ready&&location.hash==='#journals'&&!query.get('paper')&&!modal.open)openJournals();
 if(back){
    if(back.href&&!back.pair)$$('a[href]').find(a=>a.href===back.href)?.focus({preventScroll:true});
    if(tab==='home'){
       const list=$('#catalog .result-list'),news=$('#latest .news-window');
       if(list)list.scrollTop=back.listTop||0;
       if(news)news.scrollTop=back.newsTop||0
    }
    scrollTo(0,back.y);
    if(tab==='home'&&back.map)worldMap(back.map);
 }else if(tab==='home'&&pageNo>1||location.hash==='#catalog')$('#catalog')?.scrollIntoView();
 else if(tab==='about'&&location.hash==='#coverage')jumpCoverage();
 else if(tab==='about'&&['#checks','#journal-metrics'].includes(location.hash))$(location.hash)?.scrollIntoView();
 else if(!initial&&url.hash&&!document.getElementById(url.hash.slice(1)))scrollTo(0,0);
 const key=query.get('paper');
 if(!key&&tab==='home'&&!modal.open){
   if(query.has('pair'))openPair(query.get('pair'),back?.pair);
   else if(query.has('map'))openSharedMap();
 }
 if(key&&new URL(location.href).searchParams.get('paper')===key){
   if(correctedId(key)!==key){const u=new URL(location.href);u.searchParams.set('paper',correctedId(key));history.replaceState(history.state,'',u);query=u.searchParams}
   // A corrected earthquake match may have moved the citation into the
   // subject library. Resolve an old shared link without suggesting that
   // the paper still belongs to the original event.
   if(active&&!findWork(evPapers,correctedId(key))&&key.length<=300&&/^(10\.\d{4,9}\/|[a-z]+-)/i.test(key)){
     const target=new URL(eventURL(null,correctedId(key)));
     if(english)target.searchParams.set('lang','en');
     return navigate(target,{replace:true})
   }
   if(!active&&!paperMap.has(key)&&(!ready||limitedTo!==null)){
      limitedTo=null;ready=false;await fullLibrary();
      if(mine!==view)return;
      refresh()
   }
   await showWork(key,false)
 }
}
window.addEventListener('popstate',e=>{
 const url=new URL(location.href);
 if(!samePlace(url)||e.state?.atlasEntry&&e.state.atlasEntry!==entry){
    navigate(url,{pop:true,state:e.state});
    return
 }
 ++attempt;++opening;transition(false);
 const id=url.searchParams.get('paper');
 if(id){showWork(id,false);return}
 if(tab==='home'&&url.searchParams.has('pair')){openPair(url.searchParams.get('pair'));return}
 if(url.hash==='#overview'&&active&&current&&paperCount(current)){overview();return}
 if(modal.open)modal.close()
});
window.addEventListener('hashchange',()=>{
 if(!samePlace(location.href))return;
 if(tab==='about'&&location.hash==='#coverage'){jumpCoverage();return}
 if(tab==='library'&&ready&&location.hash==='#journals'&&!modal.open){openJournals();return}
 if(!active||!current||new URL(location.href).searchParams.has('paper'))return;
 if(location.hash==='#overview'&&!modal.open&&paperCount(current))overview();
 if(['#imaging','#compare'].includes(location.hash)){
   const section=document.getElementById(location.hash.slice(1));
   if(section){section.open=true;requestAnimationFrame(()=>section.scrollIntoView())}
 }
});
// Resolve a complete snapshot before changing the page. Readers in a results
// list or a dialog keep their position until they choose to load the update.
function useCatalogue(res){
 meta=res.meta;atlas=res.events;byId=new Map(atlas.map(e=>[e.i,e]));
 let moved=false;
 for(const id of savedPapers){const target=correctedId(id);if(target!==id){savedPapers.delete(id);savedPapers.add(target);moved=true}}
 if(moved)storage.set('articles',[...savedPapers]);
 for(const id of saves)if(meta.redirects?.[id]){saves.delete(id);saves.add(meta.redirects[id])}
 initResearch();
 compileSearch=window.AtlasSearch.create(atlas,meta,p=>{
   const id=D.journalKey(p);
   return [D.acronyms.get(id),...(journals.data.get(id)?.issn||[])]
 },journals.data);
 topics=Object.fromEntries(meta.topics.map(([k,z,e])=>[k,t(z,e)]));

}
let checked=Date.now(),querying=false,dismissed='';
async function published(path,version){
 // Minute buckets are shared across visitors. GitHub Pages can cache them
 // without hiding a newer deployment behind an old unversioned response.
 const controller=new AbortController();
 const timer=setTimeout(()=>controller.abort(),15000);
 try{
   const response=await fetch(base(path)+'?v='+enc(version),{signal:controller.signal,cache:'no-cache'});
   if(!response.ok)throw Error('HTTP '+response.status);
   return await response.json()
 }finally{clearTimeout(timer)}
}
function idleHome(){
 return !waiting&&tab==='home'&&scrollY<50&&pageNo===1&&scope==='focus'&&
   !(search||region||mag||year||method||sort||showLive||$('#catalog .result-list')?.scrollTop||$('#latest .news-window')?.scrollTop||location.hash||$('#q')?.value)&&
   !modal.open&&!document.hidden&&[document.body,$('#main')].includes(document.activeElement)&&
   !window.getSelection()?.toString()&&!$('#quick-events')?.matches(':hover');
}
function offerRelease(next){
 const id=next.version+'/'+next.revision;
 if(dismissed===id||$('#new-index')?.dataset.release===id)return;
 const note=document.createElement('aside');note.className='update-bar';note.id='new-index';note.setAttribute('role','status');
 note.innerHTML=`<span>${t('文库已更新，已保留阅读位置。','Updated library available.')}</span><button data-act="retry">${t('载入新版','Refresh')}</button><button class="square" aria-label="${t('稍后','Later')}">${ic('close',14)}</button>`;
 note.lastElementChild.onclick=()=>{dismissed=id;note.remove()};
 note.dataset.release=id;
 $('#new-index')?.remove();document.body.append(note)
}
async function checkRelease(){
 if(meta.at&&(showLive||!navigator.connection?.saveData))fetchLive();
 if(meta.at&&showLive&&liveDays!==1&&!navigator.connection?.saveData)fetchLive(false,1);
 if(document.hidden||!meta.at||querying||Date.now()-checked<12000)return;
 checked=Date.now();querying=true;
 try{
  const release=await published('release.json',Math.floor(checked/60000));
  if(!release?.revision||!release.version||!(Date.parse(release.at)>=Date.parse(meta.at)))return;
  if(release.version!==meta.version){offerRelease(release);return}
  const key=release.revision+'-'+Date.parse(release.at);
  const same=release.revision===meta.revision&&release.at===meta.at;
  const next=same?meta:await published('meta.json',key);
  if(next.at!==release.at||next.version!==release.version||next.revision!==release.revision)return;
  if(next.revision===meta.revision){
   if(!journals.available&&idleHome()){
     const ranks=await fetchMetrics(next.journalKey);
     if(ranks&&idleHome()){journals.configure(ranks);showLatest()}
   }
   if(next.at===meta.at){
     if(needsReview()){
       $$('.brief-sync').forEach(a=>{a.outerHTML=compactSync()});
       $$('.sync').forEach(a=>{a.outerHTML=lastSync()});
       if($('.probe-log'))$('.probe-log').outerHTML=probeReport()
     }
     return
   }
   const priorDay=beijing(meta.at).slice(0,10);
   Object.assign(meta,next);
   for(const path of localFiles.keys())if(path.endsWith('/info.json')||path==='weekly/dates.json')localFiles.delete(path);
   $$('.brief-sync').forEach(a=>{a.outerHTML=compactSync()});
   if(tab==='home'&&priorDay!==beijing(next.at).slice(0,10)&&!$('#quick-events')?.contains(document.activeElement))quickEvents(atlas,next.at);
   if(tab==='event'){
     const panel=$('.lookup-info');
     try{
       const info=await read('e/'+active+'/info.json',true);
       if(panel&&!panel.contains(document.activeElement)){const open=panel.open;panel.outerHTML=lookupInfo(info.lookup);if(open)$('.lookup-info').open=true}
     }catch{/* Leave the last confirmed event check on a transient error. */}
   }
   if(tab==='about'&&$('.probe-log'))$('.probe-log').outerHTML=probeReport();
   if(tab==='about'&&!modal.open&&!$('#main').contains(document.activeElement)){
     const open=$$('.check-log').map(d=>d.open);about();$$('.check-log').forEach((d,i)=>d.open=!!open[i])
   }else document.querySelectorAll('.sync').forEach(node=>{node.outerHTML=lastSync()});
   return
  }
  if(tab==='home'&&(idleHome()||quickStamp!==next.at)&&!modal.open){
    try{
      const reloadRanks=next.journalKey!==meta.journalKey||!journals.available;
      const [updated,latest,ranks]=await Promise.all([published('catalog.json',key),published('recent.json',key),
        reloadRanks?fetchMetrics(next.journalKey):null]);
      if(updated.meta.revision===next.revision&&updated.meta.at===next.at&&updated.meta.version===next.version&&updated.meta.journalKey===next.journalKey){
       const ids=new Set(updated.events.map(e=>e.i));
       if(idleHome()&&ids.size===next.events&&latest.every(p=>ids.has(p.events[0]))){
         if(reloadRanks)journals.configure(ranks);
         discardIndex();useCatalogue(updated);recentRows=latest;
         $('#new-index')?.remove();
         header();$('.metrics').innerHTML=stats();$('.kicker .brief-sync').outerHTML=compactSync();
         quickEvents(atlas,meta.at);renderEventDirectory();showLatest();
         notify(t('已更新震例目录与研究动态','Events and recent papers updated'));
         return
       }
       if(tab==='home'&&!modal.open&&!$('#quick-events').contains(document.activeElement)&&!$('#quick-events').matches(':hover')){
         quickEvents(updated.events,next.at);
       }
      }
    }catch{/* A partial deployment must not replace the loaded catalogue. */}
  }
  offerRelease(next);
 }catch{/* A failed background check should not interrupt ongoing work. */}
 finally{querying=false}
}
document.addEventListener('visibilitychange',checkRelease);
window.addEventListener('pageshow',checkRelease);
window.addEventListener('focus',checkRelease);
window.addEventListener('online',checkRelease);
setInterval(checkRelease,60000);
async function fetchMetrics(expected=''){
 const controller=new AbortController();
 const timeout=setTimeout(()=>controller.abort(),4500);
 try{
   const url=base('metrics/journals.json')+(expected?'?rev='+enc(expected):'');
   const r=await fetch(url,{cache:'no-cache',signal:controller.signal});
   if(r.ok){
     const value=await r.json();
     if(!expected||value?.catalogue===expected)return value;
   }
 }catch{/* The research catalogue can be read even without indicators. */}
 finally{clearTimeout(timeout)}
}
function failure(e){
  console.error(e);
  $('#main').innerHTML=`<div class="wrap initial">${blank(t('暂时无法读取文库','Could not load library'),t('请检查网络，或稍后重新加载。','Check your network or try again shortly.'))}<div class="actions"><a class="line" href="${base()}">${t('返回首页','Go home')}</a><button class="primary-button" data-act="retry">${t('重新加载','Reload')}</button></div></div>`;
}
async function init(){
 try{
    if('scrollRestoration' in history)history.scrollRestoration='manual';
    document.documentElement.lang=english?'en':'zh-CN';
    const initialMetrics=fetchMetrics();
    if(tab==='library')previewRequest=previewIndex();
    useCatalogue(await read('catalog.json'));
    rankRequest=initialMetrics.then(async value=>{
      if(value&&meta.journalKey&&value.catalogue!==meta.journalKey)value=await fetchMetrics(meta.journalKey);
      journals.configure(value)
    });
    await navigate(location.href,{initial:true})
 }catch(e){failure(e)}
}
init();
})();
