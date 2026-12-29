"use strict";
window.QuakeJournals = ({t,ic,esc,fmt,enc,base,linkOut,showDialog,$}) => {
 const D=window.QuakeDiscovery, data=new Map();
 let years={cas:2025,jcr:2025}, loaded=false, source='https://github.com/hitfyd/ShowJCR';
 // Domestic indicators are a separate, dated catalogue. Never put them in
 // m.if or m.jcr. Those fields are reserved for the JCR edition.
 const cscdList='https://keyanchu.yeu.edu.cn/_upload/article/files/82/20/22f6199b494ca98bbb42fc53a098/f3261cf2-1e71-4ed1-a7e6-715e756b4fe2.pdf';
 const vipList='https://www.cqvip.com/journal/search?code=s_121990%26s_122047';
 const domestic=new Map([
   // Print ISSN → 2026 VIP factor (preserve precision), VIP page ID, 2025–26 CSCD.
   ['1671-8860',['2.819','92848A','core']],
   ['0253-4967',['1.051','95728X','core']],
   ['0253-3782',['1.230','93548X','core']],
   ['1001-4683',['1.275','95750X']],
   ['1000-3274',['1.317','92280X','extended']],
   ['1001-8956',['1.105','97898X']],
   ['1000-0844',['1.357','92873A','core']],
   ['1671-5942',['1.233','95685A','core']],
   ['1007-6069',['0.971','93082X']],
   ['1000-2383',['3.226','94035A','core']],
   ['1674-7240',['2.496','98491A','core']],
   ['1003-1375',['0.512']],
   ['2096-7780',['1.017']]
 ]);
 const cscd=m=>m?.cn?.[2]==='core'?t('核心','Core'):m?.cn?.[2]==='extended'?t('扩展','Extended'):'';
 const vipName=()=>t('维普影响因子','VIP IF');
 function configure(payload) {
   data.clear();
   loaded=false;
   if (!payload?.journals || !payload.casYear || !payload.jcrYear) return;
   for(const [k,issn] of Object.entries(payload.serials||{}))data.set(D.titleKey(k),{issn});
   for(const [k,v] of Object.entries(payload.journals))data.set(D.titleKey(k),v);
   for(const [key,m] of data){
     const match=m.issn?.find(i=>domestic.has(i));
     if(match&&!m.if&&!m.jcr&&!m.cas)data.set(key,{...m,cn:domestic.get(match)})
   }
   years={cas:payload.casYear,jcr:payload.jcrYear};
   if(/^https:\/\/github\.com\/hitfyd\/ShowJCR\/tree\/[0-9a-f]{40}$/.test(payload.source))source=payload.source;
   loaded=true;
 }
 const impact=m=>m?.if==='<0.1'?'&lt;0.1':Number(m.if).toFixed(1);
 const partitions=m=>[...new Set(Object.values(m?.jcr||{}))].sort().map(n=>'Q'+n);
 const areaNames={'地球科学':'Earth sciences','工程技术':'Engineering','环境科学与生态学':'Environmental sciences & ecology','物理与天体物理':'Physics & astrophysics','综合性期刊':'Multidisciplinary','医学':'Medicine','社会学':'Sociology','数学':'Mathematics','计算机科学':'Computer science','教育学':'Education','生物学':'Biology','农林科学':'Agriculture & forestry','化学':'Chemistry','心理学':'Psychology','经济学':'Economics','管理学':'Management','材料科学':'Materials science','文学':'Literature','历史学':'History','哲学':'Philosophy','艺术学':'Arts'};
 const casLabel=n=>t('中科院 '+n+'区','CAS '+n);
 const journalURL=name=>base('?tab=library&kind=article&journal='+enc(name));
 const summary=m=>[
   cscd(m)?'CSCD '+cscd(m)+' (2025–2026)':'',
   m.cn?vipName()+' '+m.cn[0]+' (2026)':'',
   m.cas?casLabel(m.cas)+' ('+years.cas+')':'',
   m.jcr?'JCR '+partitions(m).join(' / ')+' ('+years.jcr+')':'',
   m.if?'IF '+(m.if==='<0.1'?m.if:Number(m.if).toFixed(1))+' ('+years.jcr+')':''
 ].filter(Boolean).join(' · ');
 function badges(m) {
   if(!m)return '';
   const qs=partitions(m);
   const part=(key,label,text,level='')=>'<span class="rank-'+key+'"'+(level?' data-level="'+level+'"':'')+'>'+label+' <b>'+text+'</b></span>';
   if(m.cn)return (cscd(m)?part('cscd','CSCD',cscd(m)):'')+part('vip',vipName(),m.cn[0]);
   return (m.cas?part('cas',t('中科院','CAS'),t(m.cas+'区',m.cas),m.cas):'')+
     (qs.length?part('jcr','JCR',qs[0]+(qs.length>1?'<sup>+</sup>':''),qs[0].slice(1)):'')+
     (m.if?part('if','IF',impact(m)):'');
 }
 function inline(p) {
   const m=data.get(D.journalKey(p));
   return m&&summary(m)?'<span class="rank-set" title="'+esc(summary(m))+'">'+badges(m)+'</span>':'';
 }
 function venue(p,where='list') {
   const title=esc(p.journal||t('刊名待核','Venue not recorded'));
   if(p.kind!=='article'||!p.journal)return '<span class="venue">'+title+'</span>';
   const m=data.get(D.journalKey(p)),name=esc(p.journal);
   const hasMetrics=m&&summary(m);
   const hint=t('查看期刊指标和来源','Journal metrics and sources')+(hasMetrics?' · '+hasMetrics:'');
   const link='<a class="venue" href="'+esc(journalURL(p.journal))+'" '+(where==='list'?'data-act="journal-name" data-key="'+name+'" ':'')+'title="'+esc(t('筛选此刊论文','Filter by journal'))+'">'+title+'</a>';
   const ranks=hasMetrics?'<button class="rank-set" data-act="'+(where==='note'?'note-ranks':'journal-info')+'" data-key="'+name+'" aria-label="'+esc(hint)+'" title="'+esc(hint)+'">'+badges(m)+'</button>':'';
   return '<span class="venue-group">'+link+ranks+'</span>';
 }
 function attribution() {
   return `<span class="rank-attribution">${t('中科院大类','CAS major division')} ${years.cas} · JCR / IF ${years.jcr} · ${linkOut(source,'ShowJCR '+ic('upRight',12))}</span>`;
 }
 function policy() {
   return t('多学科期刊按最佳 JCR 分区筛选和排序，+ 表示还有其他分区。缺失指标排在末尾。','Filters and sorting use the best JCR quartile. + indicates additional quartiles. Missing values sort last.');
 }
 function detail(name) {
   const m=data.get(D.titleKey(name));
   return `<div class="rank-details">
    ${m?.issn?.length?`<div class="serials">ISSN ${m.issn.map(i=>linkOut('https://portal.issn.org/resource/ISSN/'+enc(i),esc(i)+' '+ic('upRight',11))).join(' / ')}</div>`:''}
    ${m?.cn?`${cscd(m)?`<div><strong>CSCD 2025–2026</strong><span>${linkOut(cscdList,'CSCD '+cscd(m)+' '+ic('upRight',12))}</span></div>`:''}
    <div><strong>${vipName()} 2026</strong><span>${linkOut(m.cn[1]?'https://www.cqvip.com/journal/'+m.cn[1]+'/detail':vipList,m.cn[0]+' '+ic('upRight',12))}</span></div>
    <p>${t('维普按自己的来源期刊和引文库计算影响因子。该数值单独列出，未参与 JCR 影响因子排序。','The VIP figure uses a different citation database. It is excluded from the JCR impact factor order.')}</p>`:''}
    ${m?.cas?`<div><strong>${t('中科院分区','CAS division')} ${years.cas}</strong><span>${esc(t(m.area,areaNames[m.area]||m.area))}　${t(m.cas+' 区','Tier '+m.cas)}</span></div>`:''}
    ${m?.if?`<div><strong>${t('影响因子','Impact factor')} ${years.jcr}</strong><span>${impact(m)}</span></div>`:''}
    ${m?.jcr?`<div><strong>JCR ${years.jcr}</strong><div>${Object.entries(m.jcr).map(([subject,q])=>`<p><b>Q${q}</b> ${esc(subject.slice(0,1)+subject.slice(1).toLowerCase())}</p>`).join('')}</div></div>`:''}
    ${!m?.cn&&(!m?.cas||!m?.if||!m?.jcr)?`<p class="rank-missing">${t('未列出的指标暂无可靠匹配。','Unlisted indicators could not be matched reliably.')}</p>`:''}
    <p>${t('以上为该刊在标注年份的指标，无法据此判断单篇论文质量。','These journal-level indicators refer to the stated editions and do not measure the quality of this paper.')}</p>
    ${m?.cn?linkOut(vipList,t('维普期刊目录','VIP directory')+' '+ic('upRight',12)):attribution()} <a class="rank-help" href="${base('?tab=about#journal-metrics')}">${t('指标说明','About metrics')}</a>
   </div>`;
 }
 function note(p) {
   if(p.kind!=='article'||!p.journal)return '';
   return `<details class="rank-note" id="journal-detail"><summary>${ic('graph',16)}${t('期刊指标与来源','Journal metrics and sources')}${ic('chevron',15)}</summary>${detail(p.journal)}</details>`;
 }
 function info(name) {
   showDialog(`<div class="eyebrow">${t('期刊指标','Journal metrics')}</div><h2 id="dialog-title">${esc(name)}</h2>${detail(name)}
    <a class="primary-button" href="${esc(journalURL(name))}">${ic('book',16)} ${t('在文库查看本刊论文','All papers in this journal')}</a>`,'journal-detail');
 }
 function about() {
   return `<section id="journal-metrics"><h2>${t('期刊分区和影响因子','Journal metrics')}</h2>
    <p>${t('仅为期刊论文匹配刊名。优先按维护清单中的 ISSN 核对期刊，其他采用规范化全名匹配。刊名有歧义、缺少指标或版本未覆盖时留空。','We match journal articles only, using curated title-to-ISSN mappings or normalized full titles. Ambiguous and missing indicators are left blank.')}</p>
    <p>${t('中科院分区采用 2025 年升级版大类，文献情报中心已于 2026 年起停止更新。JCR 分区和影响因子使用 2025 指标年数据，发布于 2026 年。','CAS tiers use the 2025 major divisions. CAS stopped issuing new tables in 2026. JCR quartiles and impact factors use the 2025 metric year, released in 2026.')} ${policy()} ${t('点刊名筛选同刊论文，点指标查看各学科。指标只描述期刊，不评价论文。','Select the journal to filter papers or a badge for all categories. Indicators describe journals, not individual studies.')}</p>
    <p>${t('部分中文期刊没有可核实的上述三项指标。我们按 ISSN 单独列出维普 2026 版影响因子和 CSCD 2025–2026 年的收录类别。两者均不用于中科院或 JCR 分区筛选，维普数值也不计入 IF 排序。','Some Chinese titles have separate 2026 VIP impact factors or 2025–2026 CSCD coverage, matched by ISSN. These do not affect CAS or JCR filters or impact factor sorting.')} ${linkOut(vipList,t('维普期刊目录','VIP directory'))}　${linkOut(cscdList,t('CSCD 来源期刊','CSCD source list'))}</p>
    <p>${t('新增期刊随文献入库核对，指标年份单独更新。来源暂时不可用时保留上次核对结果。','New titles are checked during ingestion. Metric editions are updated separately. The last verified snapshot remains available during source outages.')}</p>
    <p>${attribution()}　${linkOut('https://las.cas.cn/news/tzgg/202603/t20260327_8178738.html',t('中科院声明','CAS notice'))}　${linkOut('https://supportcenter.clarivate.com/s/article/Journal-Citation-Reports-Quartile-rankings-and-other-metrics?language=en_US',t('JCR 计算方法','JCR methodology'))}　${linkOut(base('metrics/LICENSE.txt'),'GPL-3.0')}</p></section>`;
 }
 function sortChoices() {
   return [['journal',t('期刊 A–Z','Journal A–Z')],['volume',t('同刊篇数 ↓','Papers / title ↓')],
     ...(loaded?[['impact',t('影响因子 ↓','Impact factor ↓')],['jcr',t('JCR Q1 优先','JCR Q1 first')],['cas',t('中科院 1区优先','CAS 1 first')]]:[])];
 }
 // Only exact, curated abbreviations take precedence over partial matches.
 // For example a compacted title ending in “...engineering (JISE)” contains GJI.
 const compact=word=>D.key(word).replaceAll(' ','');
 const shortNames=new Map();
 for(const [id,label] of D.acronyms){
   const code=compact(label.replace(/^[\u3400-\u9fff]+\s+/u,''));
   if(!code)continue;
   if(!shortNames.has(code))shortNames.set(code,new Set());
   shortNames.get(code).add(id);
 }
 function chooser(rows,state,apply) {
   const table=state.titles?D.group(state.titles.map(([journal,n])=>({kind:'article',journal,n})),data,p=>p.n):D.group(rows,data);
   const groups=Array.from(table.values());
   const searchKeys=new Map();
   function keywords(g){
     if(!searchKeys.has(g.id)){
       const fields=[g.id,g.name,D.acronyms.get(g.id),...(g.metrics?.issn||[])];
       searchKeys.set(g.id,[...new Set(fields.filter(Boolean).map(compact))]);
     }
     return searchKeys.get(g.id);
   }
   const current=D.titleKey(state.journal);
   const favorites=['PNAS','GRL','EPSL'].map(label=>groups.find(g=>D.acronyms.get(g.id)===label)).filter(Boolean);
   let sort='volume',direction=1,limit=36,filtered=[],unique=null;
   const choice=(id,title,v,label)=>`<select id="${id}" name="${id}" aria-label="${title}"><option value="">${title}</option>${[1,2,3,4].map(n=>`<option value="${n}" ${String(n)===v?'selected':''}>${label(n)}</option>`).join('')}</select>`;
   const columns=[['journal',t('期刊名称','Journal')],['cas',t('中科院','CAS')],['jcr','JCR'],['impact','IF'],['volume',t('篇数','Papers')]];
   showDialog(`<div class="eyebrow">${t('文献检索','Research library')}</div><h2 id="dialog-title">${t('按期刊筛选','Filter by journal')}</h2>
    <div class="find-journal"><label>${ic('search',17)}<input type="search" id="journal-q" name="journal-q" autocomplete="off" spellcheck="false" aria-label="${t('查找刊名、缩写或 ISSN','Find title, abbreviation or ISSN')}" placeholder="${t('刊名、缩写或 ISSN，如 PNAS…','Title, abbreviation or ISSN, e.g. PNAS…')}"></label>
     ${loaded?choice('choose-cas',t('中科院分区','CAS tier'),state.cas,casLabel)+choice('choose-jcr',t('JCR 分区','JCR quartile'),state.jcr,n=>'JCR Q'+n):''}
    </div>
    ${favorites.length?`<nav class="journal-shortcuts" aria-label="${t('重点期刊','Journal shortcuts')}">${favorites.map(g=>`<button type="button" data-shortcut="${esc(D.acronyms.get(g.id))}" title="${esc(g.name)}">${esc(D.acronyms.get(g.id))}<span>${fmt(g.count)}</span></button>`).join('')}</nav>`:''}
    <div class="journal-head"><span id="journal-count" role="status"></span><button id="journal-reset">${t('清除筛选','Clear filters')}</button></div>
    <div class="journal-scroll" tabindex="0" aria-label="${t('期刊列表','Journals')}">
     <table class="journal-table"><thead><tr>${columns.map(([k,label])=>`<th scope="col"><button type="button" data-column="${k}">${label}<span></span></button></th>`).join('')}</tr></thead><tbody id="journal-list"></tbody></table>
     <button type="button" class="more" id="journal-more">${t('显示更多期刊','Show more journals')}${ic('chevron',14)}</button>
    </div>
    <p class="journal-rule">${loaded?attribution()+' '+policy():t('期刊指标暂未加载，可按刊名筛选。','Metrics unavailable. Filter by title instead.')}</p>
    <div class="journal-apply"><span>${t('点刊名只看该刊论文','Select a journal to narrow results')}</span><button type="button" class="primary-button" id="journal-apply"></button></div>`,'journal-picker');
   const input=$('#journal-q'),cas=$('#choose-cas'),jcr=$('#choose-jcr'),more=$('#journal-more'),list=$('#journal-list'),accept=$('#journal-apply');
   function chosen(name) {
     $('#modal').close();
     apply(name,cas?.value||'',jcr?.value||'');
   }
   function render(extend=false) {
     const text=input.value.normalize('NFKC').trim().replace(/^《(.+)》$/u,'$1');
     const canonical=D.titleKey(text),needle=canonical.replaceAll(' ','');
     const serial=needle.match(/^(?:(?:e|p|print|online)?issn(?:l|print|online)?)?(\d{7}[\dx])$/)?.[1];
     const exactCode=table.has(canonical)?null:shortNames.get(needle);
     if(!extend){
       limit=36;
       filtered=groups.filter(g=>{
         if(!D.accepts(g.metrics,cas?.value,jcr?.value))return false;
         if(!needle)return true;
         if(serial)return (g.metrics?.issn||[]).some(number=>compact(number)===serial);
         if(exactCode)return exactCode.has(g.id);
         return g.id===canonical||keywords(g).some(word=>word.includes(needle));
       }).sort((a,b)=>{
         const missing=g=>sort==='impact'?g.metrics?.if==null:sort==='cas'||sort==='jcr'?!g.metrics?.[sort]:false;
         return Number(b.id===canonical)-Number(a.id===canonical) || Number(missing(a))-Number(missing(b)) || D.compare(a,b,sort)*direction || D.compare(a,b,'volume') || D.compare(a,b,'journal');
       });
       $('.journal-scroll').scrollTop=0;
     }
     const n=filtered.reduce((sum,g)=>sum+g.count,0);
     $('#journal-count').textContent=t(fmt(filtered.length)+' 本期刊，'+fmt(n)+' 篇论文',fmt(filtered.length)+' journals, '+fmt(n)+' papers');
     unique=needle&&(filtered.length===1||filtered[0]?.id===canonical)?filtered[0]:null;
     accept.disabled=!!needle&&!unique;
     accept.textContent=unique?t('查看该刊','Show journal'):needle?t('请选择期刊','Select a journal'):t('查看 '+fmt(n)+' 篇论文','Show '+fmt(n)+' papers');
     if(!n)accept.disabled=true;
     for(const el of document.querySelectorAll('[data-column]')){
       const isOn=el.dataset.column===sort, asc=(['impact','volume'].includes(sort)?-1:1)*direction>0;
       el.parentElement.setAttribute('aria-sort',isOn?(asc?'ascending':'descending'):'none');
       el.querySelector('span').textContent=isOn?(asc?'↑':'↓'):'';
     }
     const start=extend?limit-36:0;
     const body=filtered.slice(start,limit).map((g,i)=>{
       const m=g.metrics, qs=partitions(m);
       return `<tr ${current===g.id?'class="chosen"':''}>
        <th scope="row"><button type="button" data-pick="${start+i}">${esc(g.name)}${current===g.id?ic('check',15):''}</button>${m?.cn?`<small class="table-domestic">${cscd(m)?'CSCD '+cscd(m)+' · ':''}${vipName()} ${m.cn[0]}</small>`:''}</th>
        <td>${m?.cas?`<span class="rank-cas" data-level="${m.cas}">${t(m.cas+'区',String(m.cas))}</span>`:'–'}</td>
        <td>${qs.length?`<span class="rank-jcr" data-level="${qs[0].slice(1)}" title="${qs.join(' / ')}">${qs[0]}${qs.length>1?'<sup>+</sup>':''}</span>`:'–'}</td>
        <td>${m?.if?`<span class="rank-if">${impact(m)}</span>`:'–'}</td>
        <td>${fmt(g.count)}</td></tr>`;
     }).join('');
     if(extend)list.insertAdjacentHTML('beforeend',body);
     else list.innerHTML=body||`<tr><td colspan="5">${t('没有匹配的期刊，试试全名或减少筛选条件。','No matching titles. Try the full name or remove a filter.')}</td></tr>`;
     more.hidden=limit>=filtered.length;
   }
   for(const button of document.querySelectorAll('.journal-shortcuts button')){
     button.addEventListener('click',()=>{
       input.value=button.dataset.shortcut;
       if(cas)cas.value='';
       if(jcr)jcr.value='';
       render();
       if(unique)chosen(unique.name);
     });
   }
   input.addEventListener('input',()=>render());
   input.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.isComposing&&unique){e.preventDefault();chosen(unique.name)}});
   for(const el of [cas,jcr])el?.addEventListener('change',()=>render());
   more.addEventListener('click',()=>{const first=limit;limit+=36;render(true);list.querySelector('[data-pick="'+first+'"]')?.focus()});
   $('.journal-table').addEventListener('click',e=>{
     const head=e.target.closest('button[data-column]');
     if(head){direction=sort===head.dataset.column?-direction:1;sort=head.dataset.column;render();return}
     const pick=e.target.closest('button[data-pick]');
     if(pick)chosen(filtered[Number(pick.dataset.pick)].name);
   });
   $('#journal-reset').addEventListener('click',()=>{input.value='';if(cas)cas.value='';if(jcr)jcr.value='';render();input.focus()});
   accept.addEventListener('click',()=>chosen(unique?.name||''));
   render();
   if(matchMedia('(pointer:fine)').matches)input.focus();
 }
 return {configure,data,inline,venue,chooser,info,note,about,sortChoices,policy,attribution,get available(){return loaded}};
};
