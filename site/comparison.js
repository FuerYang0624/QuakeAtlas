"use strict";
// The directory already knows the headline counts. Load a single small index
// of grouped paper tags and shared memberships when a comparison is requested.
(() => {
 function series(index,events,topics,totals){
   const left=index.topics[events[0].i]||{},right=index.topics[events[1].i]||{};
   const rows=[];
   for(const key of Object.keys(topics)){
     const counts=[left[key]||0,right[key]||0];
     if(!(counts[0]+counts[1]))continue;
     const shares=counts.map((n,i)=>totals[i]?n/totals[i]:0);
     rows.push({key,counts,shares,score:shares[0]+shares[1]});
   }
   // Weight each side equally. A large literature should not determine both
   // sides' first six topics. Keep the catch-all at the end of the full list.
   rows.sort((a,b)=>Number(a.key==='other')-Number(b.key==='other')||b.score-a.score);
   const pair=events.map(e=>e.i).sort((a,b)=>a-b).join('-');
   return {rows,shared:index.shared[pair]||0}
 }
 if(typeof module!=='undefined'&&module.exports){module.exports={series};return}

 function open({events,all,suggested,topics,asOf,t,ic,abbr,esc,fmt,label,match,eventURL,total,recent,readIndex,showDialog,setPair,copyLink,initial}){
   const letter=i=>i?'B':'A';
   const date=e=>e.d.replaceAll('-','.');
   const mag=e=>esc(e.mt)+' '+e.m.toFixed(1);
   const title=i=>t('更换震例 ','Change event ')+letter(i);
   const find=t('输入地名、日期或震例编号','Search by name, date or ID');
   const close=t('取消','Cancel');
   const change=t('更换','Change');
   const heading=t('震例对读','Compare earthquakes');
   const headline=t('论文与预印本','Papers & preprints');
   const windowName=t('近 90 天','Last 90 days');
   const link=(e,query='')=>eventURL(e.i)+'?kind=research'+query+'#catalog';
   const copy=t('复制链接','Copy link');
   showDialog(`<div class="eyebrow"><h2 id="dialog-title">${ic('compare',21)}${heading}</h2>
     <button class="pair-copy">${ic('copy',15)}${copy}</button></div>
     <div class="pair-frame"><div class="pair-heads"></div>
     <section class="pair-picker" hidden>
      <label class="pair-query">${ic('search',17)}<input type="search" autocomplete="off" maxlength="110" placeholder="${find}"></label>
      <button class="pair-cancel">${close}</button>
      <div class="pair-choices"></div></section>
     <div class="pair-results" aria-live="polite"></div></div>`,'pair-modal');
   const frame=document.querySelector('.pair-frame');
   const findNode=s=>frame.querySelector(s);
   const heads=findNode('.pair-heads'),picker=findNode('.pair-picker'),input=findNode('input');
   const choices=findNode('.pair-choices'),output=findNode('.pair-results');
   let slot=0,expanded=!!initial?.expanded,snapshot=null;
   function showNumbers(e,i){
     const n=total(e),count=recent(e);
     const metric=(v,txt,query='')=>{
       const value=`<b>${fmt(v)}</b><span>${txt}</span>`;
       return v?`<a href="${link(e,query)}" aria-label="${esc(label(e))} · ${txt} ${fmt(v)}">${value}</a>`:`<span>${value}</span>`;
     };
     return `<section class="pair-side pair-${i}" data-event="${e.i}">
      <div class="pair-name"><b>${letter(i)}</b><span>${mag(e)}</span>
      <button data-change="${i}" aria-label="${title(i)}" aria-expanded="false">${change} ${ic('chevron',13)}</button></div>
      <h3><a href="${eventURL(e.i)}">${esc(label(e))} ${ic('upRight',15)}</a></h3>
      <p><time datetime="${e.d}">${date(e)}</time><span>${abbr(e.i)}</span></p>
      <div class="pair-metrics">${metric(n,headline)}${metric(count,windowName,'&days=90')}</div>
     </section>`
   }
   function bar(row,i){
     const {key,counts,shares}=row;
     const e=events[i],n=counts[i],ratio=shares[i];
     const rate=n&&ratio<.01?'&lt;1%':Math.round(ratio*100)+'%';
     const val=total(e)?rate:'—';
     const body=`<span class="bar-track" aria-hidden="true"><i style="width:${ratio*100}%"></i></span>
      <span class="pair-count"><b>${fmt(n)}</b><small>${val}</small></span>`;
     const desc=`${esc(label(e))} · ${esc(topics[key])} · ${n} / ${total(e)} (${val})`;
     return n?`<a class="bar-cell pair-${i}" href="${link(e,'&method='+encodeURIComponent(key))}" title="${desc}" aria-label="${desc}">${body}</a>`:
       `<span class="bar-cell pair-${i}">${body}</span>`;
   }
   function chart(){
     if(!snapshot||!frame.isConnected)return;
     const {rows,shared}=series(snapshot,events,topics,events.map(total));
     const more=rows.length>6,part=expanded?rows:rows.slice(0,6);
     const common=t('共同收录 '+fmt(shared)+' 篇',fmt(shared)+(shared===1?' shared paper':' shared papers'));
     output.innerHTML=`<div class="pair-title"><h3>${t('研究方向','Research topics')}</h3>
      ${shared?`<a href="${link(events[0],'&shared='+events[1].i)}">${common} ${ic('arrow',14)}</a>`:`<span>${t('暂无共同收录','No shared papers')}</span>`}</div>
      ${part.length?`<div class="pair-legend"><span>${t('篇数 / 占比','Count / share')} · A</span><span>B · ${t('篇数 / 占比','Count / share')}</span></div>
        <div class="pair-plot">${part.map(row=>`<div class="pair-row" data-topic="${esc(row.key)}">${bar(row,0)}<span>${esc(topics[row.key])}</span>${bar(row,1)}</div>`).join('')}</div>`:''}
      ${more?`<button class="pair-all" aria-expanded="${expanded}">${expanded?t('收起方向','Show fewer'):t('全部研究方向','All topics')+' ('+rows.length+')'} ${ic('chevron',13)}</button>`:''}
      <p class="pair-note">${events.some(e=>!total(e))?t('暂无论文或独立预印本的震例，方向占比以横线标记。','A dash indicates no papers or preprints for that event.'):
       t('条长表示该方向占各自论文与独立预印本的比例。一篇可属多个方向。点数字或条形查看文献。','Bars show each topic’s share of papers and standalone preprints for that event. Topics can overlap. Select a count or bar to read.')}
       <span>${t('统计截至','As of')} ${asOf}</span></p>`;
     const fold=findNode('.pair-all');
     if(fold)fold.onclick=()=>{expanded=!expanded;chart();findNode('.pair-all').focus({preventScroll:true});if(!expanded)findNode('.pair-title').scrollIntoView({block:'nearest'})};
   }
   async function request(){
     output.setAttribute('aria-busy','true');
     output.innerHTML=`<div class="pair-loading" aria-label="${t('正在统计研究方向','Retrieving topic counts')}"></div>`;
     try{
       snapshot=await readIndex();
       if(!frame.isConnected)return;
       chart();
       if(initial){
         const target=Array.from(frame.querySelectorAll('a')).find(a=>a.href===initial.href);
         target?.focus({preventScroll:true});
         frame.closest('dialog').scrollTop=initial.scroll||0;
       }
     }catch{
       if(!frame.isConnected)return;
       output.innerHTML=`<div class="pair-error">${t('本期方向统计暂不可用，仍可查看两场的文献。','Topic counts unavailable. Both reading lists are still accessible.')} <button>${t('重试','Retry')}</button></div>`;
       findNode('.pair-error button').onclick=request
     }finally{output.removeAttribute('aria-busy')}
   }
   function refresh(){
     heads.innerHTML=events.map(showNumbers).join('');
     setPair(events);
     chart();
   }
   function suggest(){
     const q=input.value.trim(),other=events[1-slot],used=new Set(events.map(x=>x.i));
     const siblings=other.s?all.filter(e=>e.s===other.s):[];
     const possible=q?all.filter(match(q)).sort((a,b)=>total(b)-total(a)||b.d.localeCompare(a.d)):[...siblings,...suggested,...all];
     const picks=[];
     for(const e of possible){
       if(used.has(e.i))continue;
       used.add(e.i);picks.push(e);
       if(picks.length===8)break;
     }
     choices.innerHTML=picks.map(e=>`<button class="pair-pick" data-pick="${e.i}"><b>${mag(e)}</b><span>${esc(label(e))}
       ${e.s&&e.s===other.s?`<em>${t('同一序列','Same sequence')}</em>`:''}</span><time>${date(e)}</time><small>${abbr(e.i)}</small></button>`).join('')||
       `<p class="pair-note" role="status">${t('没有其他匹配震例，请换一个地名或编号。','No other matching events. Try another name or ID.')}</p>`;
     choices.scrollTop=0;
   }
   const trigger=()=>findNode('[data-change="'+slot+'"]');
   function cancel(){
     picker.hidden=true;output.hidden=false;
     trigger().setAttribute('aria-expanded','false');trigger().focus({preventScroll:true});
   }
   heads.onclick=ev=>{
     const node=ev.target.closest('[data-change]');if(!node)return;
     if(!picker.hidden&&slot===+node.dataset.change){cancel();return}
     trigger().setAttribute('aria-expanded','false');
     slot=+node.dataset.change;
     picker.hidden=false;output.hidden=true;
     node.setAttribute('aria-expanded','true');
     input.value='';input.setAttribute('aria-label',title(slot)+' · '+find);
     suggest();input.focus();
   };
   frame.closest('dialog').querySelector('.pair-copy').onclick=()=>copyLink(events);
   input.oninput=suggest;
   findNode('.pair-cancel').onclick=cancel;
   picker.onkeydown=ev=>{
     if(ev.isComposing)return;
     if(ev.key==='Escape'){ev.preventDefault();cancel();return}
     const focused=ev.target.closest('[data-pick]');
     if(ev.key==='Enter'&&ev.target===input){ev.preventDefault();findNode('[data-pick]')?.click()}
     if(ev.key==='ArrowDown'||ev.key==='ArrowUp'){
       const next=ev.key==='ArrowDown'?(focused?focused.nextElementSibling:findNode('[data-pick]')):focused?.previousElementSibling||input;
       ev.preventDefault();next?.focus()
     }
   };
   choices.onclick=ev=>{
     const id=ev.target.closest('[data-pick]')?.dataset.pick;
     const e=id&&all.find(v=>v.i===+id);
     if(!e||events[1-slot].i===e.i)return;
     events[slot]=e;expanded=false;
     refresh();cancel()
   };
   refresh();
   request();
 }
 window.QuakeComparison={open};
})();
