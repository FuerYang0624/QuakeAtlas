"use strict";
// These are read-only, public inventory snapshots. No query leaves the site
// until the reader opens the agency's own page or time series.
(function(root){
const ngl='https://geodesy.unr.edu/',data=ngl+'gps_timeseries/IGS20/';
const noaa='https://www.ngdc.noaa.gov/';
const methods={
 0:['类型未列明','Unspecified'],1:['目击记录','Eyewitness'],2:['验潮站','Tide gauge'],
 3:['深海压力计','Deep ocean gauge'],4:['现场水位高度','Survey · water height'],
 5:['现场爬高','Survey · runup'],7:['驻波','Seiche'],8:['港内水位高度','Harbour height'],
 9:['浪溅痕迹','Splash mark'],10:['现场淹没水深','Survey · flow depth']
};
const products=[['最终日解','Final daily'],['快速日解','Rapid daily'],['5 分钟快速解','Rapid 5 min']];
const order=[2,3,5,4,10,8,9,1,7,0];
const csvCell=v=>{
 if(v==null)return '';
 if(typeof v==='number'&&Number.isFinite(v))return String(v);
 let s=String(v).replace(/[\r\n\t]/g,' ');
 if(/^\s*[=+\-@]/.test(s))s="'"+s;
 return '"'+s.replaceAll('"','""')+'"'
};
const csv=rows=>'\ufeff'+rows.map(row=>row.map(csvCell).join(',')).join('\r\n')+'\r\n';
function stationURL(name,i){
 if(!/^[0-9A-Z_]{4}$/.test(name))throw Error('Invalid site');
 if(i===0||i===1)return data+(i?'rapids':'tenv3')+'/IGS20/'+name+'.tenv3';
 if(i===2)return data+'rapids_5min/kenv/'+name+'/';
 return ngl+'NGLStationPages/stations/'+name+'.sta'
}
function gauges(item){
 const [,tid,,id,,,kind,,,,,,,place]=item;
 const dart=kind===3&&/^D(?:ART\s*)?(\d{5})\b/i.exec(place);
 return {source:noaa+'hazel/hazard-service/api/v1/tsunamis/runups/'+id,
   dart:dart?noaa+'hazard/dart/deployments/'+dart[1]+'/':'',
   event:noaa+'hazel/view/hazards/tsunami/event-more-info/'+tid}
}
function collectStations(e,rows,distance){
 const day=e.t.slice(0,10),out=[];
 for(const [name,lat,lon,...spans]of rows){
  if(Math.abs(lat-e.lat)>9.1)continue;
  const km=distance(e,lat,lon);
  if(!Number.isFinite(km)||km>1000)continue;
  const available=spans.map(span=>span&&span[0]<=day&&day<=span[1]?span:null);
  if(available.some(Boolean))out.push({name,lat,lon,km,available});
 }
 return out.sort((a,b)=>a.km-b.km||a.name.localeCompare(b.name))
}
function waterRows(e,rows){
 if(rows.some(x=>x.length!==16||x[1]!==e.wave?.id||x[2]!==e.ncei||x[0]!==e.t.slice(0,10)||x[4]!==e.wave.valid||
    !Object.hasOwn(methods,x[6])||!Number.isInteger(x[3])))throw Error('Mismatched NOAA source');
 return [...rows].sort((a,b)=>order.indexOf(a[6])-order.indexOf(b[6])||(a[11]??Infinity)-(b[11]??Infinity)||a[3]-b[3])
}
function table(e,rows,water){
 if(water)return [
  ['QuakeAtlas','origin_day_UTC','NOAA_tsunami_id','NOAA_earthquake_id','observation_id','event_validity','cause_code','method_code','latitude_deg','longitude_deg','water_value_m','inundation_horizontal_m','source_distance_km','travel_min','site','area','country','method','source','DART_archive'],
  ...rows.map(r=>[e.id,...r,methods[r[6]][1],gauges(r).source,gauges(r).dart])];
 return [
  ['QuakeAtlas','origin_UTC','station','latitude_deg','longitude_deg','epicentral_km','series','from','through','solution_days','frame','station_url','series_url'],
  ...rows.flatMap(r=>r.available.flatMap((span,i)=>span?[[e.id,e.t,r.name,r.lat,r.lon,+r.km.toFixed(3),products[i][1],...span,'IGS20',stationURL(r.name),stationURL(r.name,i)]]:[]))]
}
function create({t,ic,esc,fmt,linkOut,read,showDialog,download,distance,abbr}){
 const caption=k=>t(...methods[k]),product=i=>t(...products[i]);
 const link=(url,label)=>linkOut(url,label+ic('upRight',12));
 const source='https://doi.org/10.7289/V5PN93H7';
 const search=v=>String(v).normalize('NFKC').toLowerCase().trim();
 function buttons(e,meta){
  const obs=meta?.observations,no=obs?.byTsunami?.[e.wave?.id]?.count;
  const btn=(key,icon,text)=>`<button data-act="inventory" data-value="${key}" aria-haspopup="dialog">${ic(icon,16)}${text}${ic('upRight',14)}</button>`;
  return (obs?.ngl?.count?btn('ngl','pinpoint',t('查附近 GNSS 站','GNSS stations')):'')+
     (no?btn('water','tsunami',t('海啸观测','Tsunami observations')+' · '+fmt(no)):'')
 }
 async function open(e,meta,kind,title){
  if(!e||!['ngl','water'].includes(kind))return;
  const water=kind==='water',obs=meta?.observations;
  const ref=water?obs?.byTsunami?.[e.wave?.id]:obs?.ngl;
  if(!ref||!/^[a-f0-9]{14}$/.test(ref.key))return;
  const slug=water?String(e.wave.id):'ngl';
  const url=water?noaa+'hazel/view/hazards/tsunami/event-more-info/'+slug:ngl;
  const head=water?t('海啸观测','Tsunami observations'):t('附近的 GNSS 站','Nearby GNSS stations');
  showDialog(`<div class="eyebrow">${water?'NOAA · NCEI':'NGL · IGS20'} &nbsp; / &nbsp; ${esc(abbr(e.id))}</div>
    <h2 id="dialog-title">${head}</h2>
    <p class="inventory-event">${esc(title)} · ${esc(e.t.slice(0,16).replace('T',' '))} UTC</p>
    <div class="inventory-inner"><p role="status">${t('正在读取站点…','Loading sites…')}</p></div>`,'inventory-modal');
  const host=document.querySelector('.inventory-inner'),mod=host.closest('dialog');
  try{
   const payload=await read('observations/'+slug+'-'+ref.key+'.json');
   if(!host.isConnected||!mod.open)return;
   if(payload.id!==slug||payload.key!==ref.key||payload.rows?.length!==ref.count)throw Error('Inventory has changed');
   const rows=water?waterRows(e,payload.rows):collectStations(e,payload.rows,distance);
   const option=(v,label)=>`<option value="${v}">${esc(label)}</option>`;
   const groups=water?order.map(k=>[k,caption(k),rows.filter(r=>r[6]===k).length]).filter(g=>g[2]):
     products.map((v,i)=>[i,product(i),rows.filter(r=>r.available[i]).length]).filter(g=>g[2]);
   const choices=groups.map(([k,label,n])=>option(k,label+(water?' · '+fmt(n):''))).join('');
   const dist=[100,300,500,1000];
   const nearest=rows[0]?.km,initial=dist.find(k=>k>=300&&k>=nearest)||1000;
   const queryLabel=water?t('搜索地名或站号','Place or station'):t('搜索站码','Station code');
   const measureLabel=water?t('测量类型','Measurement'):t('解算类型','Solution');
   const originNote=water&&e.wave.valid===3?t('海啸事件可信度为「可能」。','The tsunami is classified as probable. '):'';
   const explanation=water?
    originNote+t('每行是一条记录，同一地点可能有多条。验潮站波幅、现场爬高与淹没水深含义不同，请分别比较。横向距离指淹没距离，空值表示未报告。','Rows are observations, not unique sites. Tide-gauge amplitudes, runup and flow depth have different reference levels. Horizontal values denote inundation distance. A dash means unreported.'):
    t('仅列记录日期范围覆盖发震日的站。范围内可能有缺测，位置时间序列需另算同震位移。','Series date ranges include the origin day. Check for gaps. Coseismic displacement must be estimated from the positions.');
   host.innerHTML=`<p class="inventory-guide">${explanation}</p>
     <div class="inventory-filters ${water?'is-water':''}">
      <label class="inv-find">${ic('search',16)}<input type="search" spellcheck="false" aria-label="${queryLabel}" placeholder="${queryLabel}"></label>
      <select data-f="method" aria-label="${measureLabel}">${option('',water?t('全部观测','All measurements'):t('全部解算类型','All solutions'))}${choices}</select>
      ${water?'':`<select data-f="radius" aria-label="${t('震中半径','Radius')}">${dist.map(v=>option(v,v+' km')).join('')}</select>`}
     </div>
     <div class="inv-total"><b role="status"></b><button class="inv-save">${ic('down',14)}${t('导出 CSV','Export CSV')}</button></div>
     <div class="inv-list"></div>
     <nav class="inv-pages" aria-label="${t('观测翻页','Observation pages')}"><button>${ic('prev',14)}${t('上一页','Previous')}</button><span></span><button>${t('下一页','Next')}${ic('next',14)}</button></nav>
     <div class="inv-credit">${water?
       t('数据源为 NOAA 全球历史海啸数据库。点击记录号查看原始字段。','NOAA Global Historical Tsunami Database. Select a record ID for the source fields.')+' '+link(url,'NCEI #'+slug)+' · '+link(source,'DOI'):
       t('按震中距排序。每日解为 tenv3，5 分钟快速解链接到分年目录。CSV 按站点和解算类型分行。请注明原始台网与 NGL。','Sorted by epicentral distance. Daily tenv3 files and yearly 5-minute archives. CSV has one row per station and solution. Credit the original network and NGL.')+' '+link(ngl,'NGL')+' · '+link('https://doi.org/10.1029/2018EO104623','Blewitt et al. (2018)')}</div>`;
   const find=s=>host.querySelector(s);
   const radius=find('[data-f=radius]'),filter=find('[data-f=method]'),input=find('input');
   if(radius)radius.value=String(initial);
   const previous=find('.inv-pages button:first-child'),next=find('.inv-pages button:last-child');
   const pageSize=10;
   let results=[],page=0;
   function paint(){
    const pages=Math.ceil(results.length/pageSize);
    find('.inv-total b').textContent=water?t(fmt(results.length)+' 条观测',fmt(results.length)+' records'):t(fmt(results.length)+' 个站',fmt(results.length)+' stations');
    find('.inv-save').disabled=!results.length;
    find('.inv-pages').hidden=pages<=1;
    previous.disabled=page===0;next.disabled=page+1>=pages;
    find('.inv-pages span').textContent=(page+1)+' / '+pages;
    const empty=water?t('没有符合条件的观测，请更换类型或清除搜索词。','No observations match. Clear the search or change the method.'):
      t('当前范围没有匹配站点。可扩大半径，或核对资料的截止日期。','No matching stations. Try a wider radius or check the latest dates.')+
      ' '+t('最终日解至 ','Final daily through ')+ref.final.through+' · '+t('快速解至 ','Rapid through ')+ref.rapid.through;
    find('.inv-list').innerHTML=results.length?results.slice(page*pageSize,(page+1)*pageSize).map(water?renderWater:renderSite).join(''):`<p class="inv-empty">${empty}</p>`;
   }
   function run(){
    const q=search(input.value),type=filter.value;
    results=water?rows.filter(r=>(!type||+type===r[6])&&(!q||search([r[3],...r.slice(13)].join(' ')).includes(q))):
     rows.filter(r=>r.km<=+radius.value&&search(r.name).includes(q)&&(!type||r.available[+type])).map(r=>type?{...r,available:r.available.map((a,i)=>i===+type?a:null)}:r);
    page=0;paint()
   }
   input.addEventListener('input',run);filter.addEventListener('change',run);radius?.addEventListener('change',run);
   const turn=by=>{page+=by;paint();find('.inventory-filters').scrollIntoView({block:'start'});find('.inv-total b').setAttribute('tabindex','-1');find('.inv-total b').focus({preventScroll:true})};
   previous.onclick=()=>turn(-1);next.onclick=()=>turn(1);
   find('.inv-save').onclick=()=>download(abbr(e.id)+'-'+kind+'.csv',csv(table(e,results,water)),'text/csv');
   run()
  }catch(error){
   if(host.isConnected)host.innerHTML=`<p>${t('当前快照无法读取，请刷新后重试或查看源站。','Snapshot unavailable. Refresh or open the source.')}</p>${link(url,t('查看源站','Open source'))}`
  }
 }
 const coord=(lat,lon)=>Number.isFinite(lat)&&Number.isFinite(lon)?esc(lat)+'°, '+esc(lon)+'°':'—';
 function renderSite(r){
  const {name,lat,lon,km,available}=r;
  return `<article class="inv-entry">
   <div class="inv-station"><strong>${link(stationURL(name),esc(name))}</strong><span>${coord(lat,lon)}</span><b>${km.toFixed(1)} km</b></div>
   ${available.map((span,i)=>span?`<div class="inv-series">${link(stationURL(name,i),product(i))}<span>${esc(span[0])} — ${esc(span[1])}</span><small>${fmt(span[2])} ${t('天','days')}</small></div>`:'').join('')}
  </article>`
 }
 function renderWater(r){
  const [,,,id,,,kind,lat,lon,h,x,km,travel,name,area,country]=r;
  const {source,dart}=gauges(r);
  const field=(a,b)=>`<span>${a} <b>${b}</b></span>`;
  return `<article class="inv-entry">
   <div class="inv-water"><strong>${esc(name||area||country||'—')}</strong><b>${h==null?'—':esc(h)+' m'}</b></div>
   <div class="inv-kind"><b>${caption(kind)}</b>${link(source,'#'+id)}${dart?link(dart,'DART'):''}</div>
   <div class="inv-place">${esc([area,country].filter(v=>v&&v!==name).join(' · '))} · ${coord(lat,lon)}</div>
   <div class="inv-values">${[km!=null&&field(t('距源','Source distance'),km.toFixed(1)+' km'),x!=null&&field(t('横向','Inland'),esc(x)+' m'),travel!=null&&field(t('走时','Travel'),esc(travel)+' min')].filter(Boolean).join('')}</div>
   </article>`
 }
 return {buttons,open}
}
const api={create,collectStations,waterRows,table,csv,stationURL,gauges};
if(typeof module!=='undefined'&&module.exports)module.exports=api;
else root.QuakeInventory=api
})(globalThis);
