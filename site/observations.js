"use strict";
// Optional on-demand queries only. No request is made when an event is opened.
(function(root){
const stations='https://service.earthscope.org/fdsnws/station/1/query';
const wave='https://service.earthscope.org/fdsnws/dataselect/1/query';
const products='https://catalogue.dataspace.copernicus.eu/odata/v1/Products';
const DAY=86400000;
function at(e,delta=0){return new Date(Date.parse(e.t)+delta).toISOString()}
function dates(e){
 const lat=Number(e.lat),lon=Number(e.lon);
 if(!Number.isFinite(lat)||!Number.isFinite(lon)||Math.abs(lat)>90||Math.abs(lon)>180)throw Error('Invalid origin');
 return {starttime:at(e,-60000).slice(0,19),endtime:at(e,30*60000).slice(0,19)}
}
function stationURL(e){
 return stations+'?'+new URLSearchParams({latitude:e.lat,longitude:e.lon,maxradius:5,...dates(e),
       level:'channel',channel:'BHZ,HHZ',format:'text',includerestricted:false,nodata:204})
}
function geoURL(e){
 const start=at(e,-24*DAY),end=at(e,24*DAY);
 dates(e);
 const filter="Collection/Name eq 'SENTINEL-1' and contains(Name,'_SLC_') and OData.CSC.Intersects(area=geography'SRID=4326;POINT("+e.lon+" "+e.lat+")') and ContentDate/Start gt "+start+" and ContentDate/Start lt "+end;
 return products+'?'+new URLSearchParams({'$filter':filter,'$expand':'Attributes','$orderby':'ContentDate/Start desc','$top':'100'}).toString().replaceAll('+','%20')
}
function distance(e,lat,lon){
 const r=Math.PI/180;
 return 12742*Math.asin(Math.min(1,Math.sqrt(Math.sin((lat-e.lat)*r/2)**2+Math.cos(e.lat*r)*Math.cos(lat*r)*Math.sin((lon-e.lon)*r/2)**2)))
}
function channels(e,text){
 if(!text)return [];
 if(!/^#Network\s*\|\s*Station\s*\|\s*Location\s*\|\s*Channel/.test(text))throw Error('Station response');
 const byKey=new Map(),ts=Date.parse(e.t);
 for(const row of text.split(/\r?\n/).slice(1)){
  if(!row.trim()||row.startsWith('#'))continue;
  const f=row.split('|').map(x=>x.trim());
  const [network,station,location,channel]=f;
  if(f.length<17||!(/^[A-Z0-9]{1,8}$/i.test(network)&&/^[A-Z0-9_-]{1,12}$/i.test(station)&&/^[a-z0-9_-]{0,4}$/i.test(location)&&/^[BH]HZ$/.test(channel)))continue;
  const when=x=>Date.parse(x.replace(/Z?$/,'Z'));
  if(!(when(f[15])<=ts)||f[16]&&!(when(f[16])>=ts))continue;
  const lat=Number(f[4]),lon=Number(f[5]),hz=Number(f[14]);
  if(!f[4]||!f[5]||!(Math.abs(lat)<=90&&Math.abs(lon)<=180&&hz>0&&hz<1e5))continue;
  const key=[network,station,location||'--',channel].join('.');
  const href=wave+'?'+new URLSearchParams({network,station,location:location||'--',channel,...dates(e),nodata:404});
  byKey.set(key,{key,km:Math.round(distance(e,lat,lon)),href,hz})
 }
 return [...byKey.values()].sort((a,b)=>a.km-b.km||b.hz-a.hz||a.key.localeCompare(b.key))
}
function scenes(e,data){
 if(!Array.isArray(data?.value))throw Error('SLC response');
 const groups=new Map(),origin=Date.parse(e.t);
 for(const r of data.value){
  if(!/^S1[A-Z]_[A-Z0-9]{2}_SLC_[A-Z0-9_.-]{12,145}$/i.test(r?.Name)||!/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(r.Id))continue;
  const attr=Object.fromEntries((r.Attributes||[]).map(x=>[x.Name,x.Value]));
  const number=Number(attr.relativeOrbitNumber),dir=attr.orbitDirection,mode=attr.operationalMode,pol=r.Name.split('_')[4]?.slice(-2);
  const time=Date.parse(r.ContentDate?.Start),stop=Date.parse(r.ContentDate?.End);
  if(!Number.isInteger(number)||number<1||number>175||!['ASCENDING','DESCENDING'].includes(dir)||!/^[A-Z0-9]{2}$/.test(mode)||!/^[A-Z]{2}$/.test(pol))continue;
  if(!Number.isFinite(time)||!(stop>=time)||Math.abs(time-origin)>24*DAY||time<=origin&&stop>=origin)continue;
  const id=[dir,number,mode,pol].join('.');
  if(!groups.has(id))groups.set(id,{dir,number,mode,pol,before:[],after:[]});
  groups.get(id)[time<origin?'before':'after'].push({time,date:new Date(time).toISOString().slice(0,10),name:r.Name,href:products+'('+r.Id+')'})
 }
 for(const g of groups.values()){
  g.before.sort((a,b)=>b.time-a.time);
  g.after.sort((a,b)=>a.time-b.time)
 }
 const pair=g=>Number(g.before.length>0&&g.after.length>0);
 return [...groups.values()].sort((a,b)=>pair(b)-pair(a)||a.number-b.number)
}
function bibliography(rec){
 const date=rec.t.slice(0,10),time=rec.t.slice(11,17),[year,month,day]=date.split('-');
 return 'https://www.isc.ac.uk/cgi-bin/bibsearch.pl?'+new URLSearchParams({searchshape:'GLOBAL',
   start_year:year,start_month:month,start_day:day,stime:time+'00',end_year:year,end_month:month,end_day:day,etime:time+'59',sortby:'day'})
}
function tensor(rec){
 const [yr,mo,day]=rec.t.slice(0,10).split('-').map(Number);
 return 'https://www.globalcmt.org/cgi-bin/globalcmt-cgi-bin/CMT5/form?'+new URLSearchParams({
  itype:'ymd',yr,mo,day,otype:'ymd',oyr:yr,omo:mo,oday:day,jyr:1976,jday:1,ojyr:1976,ojday:1,nday:1,
  lmw:'6.0',umw:10,lms:0,ums:10,lmb:0,umb:10,llat:-90,ulat:90,llon:-180,ulon:180,lhd:0,uhd:1000,
  lts:-9999,uts:9999,lpe1:0,upe1:90,lpe2:0,upe2:90,list:4})
}
function create({t,ic,esc,linkOut}){
 const arrow=()=>ic('upRight',13);
 const jump=(url,label,desc='')=>linkOut(url,`<span>${esc(label)}${desc?'<small>'+esc(desc)+'</small>':''}</span>${arrow()}`,'archive-row');
 function markup(e,local=''){
  const g=e.gfz,c=e.gcmt,i=e.isc,h=e.geoscope;
  const legacy=h&&h.t.slice(0,4)<'2014';
  const geo=h&&'https://geoscope.ipgp.fr/'+(legacy?'seismes/events/'+h.t.slice(0,4)+'/'+enc(h.id)+'/event.html':'index.php/en/catalog/earthquake-description?seis='+enc(h.id));
  const ref=g?'https://geofon.gfz.de/eqinfo/event.php?id='+enc(g.id):'';
  return `<section class="summary-block resources" id="observations"><h2>${t('观测与震源资料','Observations & sources')}</h2>
  ${g?jump(ref+(g.mt?'#mt':''),'GFZ · '+(g.mt?t('震源机制','Focal mechanism'):t('目录解','Bulletin')),g.id+' · '+g.type+' '+g.m+' · '+g.z+' km'):''}
  ${c?jump(tensor(c),'Global CMT · '+t('查看当日解','Daily solutions'),c.id+' · '+t('矩心深度 ','Centroid depth ')+c.center[2]+' km'):''}
  ${h?jump(geo,'IPGP · GEOSCOPE',legacy?t('历史观测档案','Historical observations'):t('波形与震源资料 · 部分含 SCARDEC 解','Waveforms · SCARDEC where available')):''}
  ${i?jump(bibliography(i),'ISC · '+t('原始震例书目','Event bibliography'),t('按发震分钟查询 · 事件 ','Search by minute · ID ')+i.id):''}
  <div class="obs-action">${local}
   <button data-act="archive" aria-expanded="false" data-value="station">${ic('waves',16)}${t('查台站与波形','Seismic stations')}${ic('next',14)}</button>
   ${e.t>='2014-04-03'?`<button data-act="archive" aria-expanded="false" data-value="sar">${ic('layers',16)}${t('查震前震后雷达影像','Radar acquisitions')}${ic('next',14)}</button>`:''}
  </div>
  <div class="obs-output" aria-live="polite"></div>
  <small class="obs-credit">${esc(e.lat)}°, ${esc(e.lon)}° · ${t('按需查询公开目录，不计入论文数。','On-demand queries. Excluded from paper counts.')}</small></section>`
 }
 function renderStations(e,text){
  const list=channels(e,text);
  if(!list.length)return t('未找到符合条件的台站记录。','No matching station records.');
  const item=x=>jump(x.href,x.key,x.km+' km · '+x.hz+' Hz · '+t('请求波形','Request waveforms'));
  return `<p>${t('震中 5° 内','Within 5°')} · ${list.length} ${t('个垂直通道','vertical channels')}</p>
   <small>${t('从震前 1 分钟到震后 30 分钟，点击请求 miniSEED。台站目录不保证波形完整。','From 1 min before to 30 min after. Request miniSEED by channel. Data may contain gaps.')}</small>
   ${list.slice(0,4).map(item).join('')}${list.length>4?`<details><summary>${t('更多通道','More channels')} (${list.length-4})</summary>${list.slice(4,100).map(item).join('')}${list.length>100?t('其余通道请查看原始目录。','See the full source for remaining channels.'):''}</details>`:''}`
 }
 function renderRadar(e,data){
  const groups=scenes(e,data);
  if(!groups.length)return data.value?.length?t('返回了影像，请到原始目录核实轨道。','Open the catalogue to check track information.'):t('该时段内未查到覆盖震中的 SLC。','No SLC scenes covering the epicentre in this window.');
  const show=rows=>rows.length?linkOut(rows[0].href,esc(rows[0].date)+arrow()):'—';
  const offer=item=>`<button data-act="scene-copy" data-value="${esc(item.name)}" title="${esc(item.name)}">${ic('copy',12)} ${esc(item.name)}</button>`;
  return `<p>Sentinel-1 SLC · ±24 ${t('天','days')}</p>
  <small>${t('仅查覆盖震中的影像。按相对轨道、方向、模式和极化分组，显示震前、震后最近日期（UTC）。干涉前还需核实覆盖及相干性。','Epicentre only. Nearest UTC dates before and after by relative track, direction, mode and polarization. Check coverage and coherence.')}</small>
  ${groups.map(g=>`<div class="obs-track"><b>${g.dir==='ASCENDING'?t('升轨','Asc.'):t('降轨','Desc.')} ${g.number} · ${g.mode} · ${g.pol}</b>
  <div>${show(g.before)}<span>→</span>${show(g.after)}</div>
  <details><summary>${t('复制影像名称','Copy product names')} (${g.before.length+g.after.length})</summary>${[...g.before,...g.after].map(offer).join('')}</details></div>`).join('')}
  ${data['@odata.nextLink']?t('结果超过 100 景，请在目录继续查询。','First 100 scenes only. See catalogue.'):''}`
 }
 const enc=encodeURIComponent;
 let controller;
 async function open(node,kind,e){
  if(!e||!['station','sar'].includes(kind))return;
  const panel=node.closest('.resources'),out=panel?.querySelector('.obs-output');
  if(!out)return;
  controller?.abort();
  const hide=node.getAttribute('aria-expanded')==='true';
  panel.querySelectorAll('[data-act=archive]').forEach(n=>n.setAttribute('aria-expanded','false'));
  if(hide){out.replaceChildren();return}
  node.setAttribute('aria-expanded','true');
  const station=kind==='station',url=station?stationURL(e):geoURL(e);
  const task=new AbortController();controller=task;
  const timer=setTimeout(()=>task.abort(),22000);
  const raw=linkOut(url,t('原始目录','Raw records')+arrow(),'raw');
  out.innerHTML=`<b>${station?'EarthScope':'Copernicus'}</b><span>${t('查询中…','Checking…')}</span>`;
  try{
   const res=await fetch(url,{credentials:'omit',referrerPolicy:'no-referrer',signal:task.signal,redirect:'error'});
   if(!res.ok)throw Error('Unavailable');
   const text=await res.text();
   if(text.length>6000000)throw Error('Large response');
   if(!out.isConnected||controller!==task)return;
   const content=station?renderStations(e,text):renderRadar(e,text?JSON.parse(text):{value:[]});
   out.innerHTML=`<b>${station?'EarthScope':'Copernicus'}</b>${content}<footer>${raw}</footer>`
  }catch(error){
   if(out.isConnected&&controller===task&&!hide&&node.getAttribute('aria-expanded')==='true')
     out.innerHTML=`<p>${t('目录暂时无法读取，可直接查源站或重试。','Catalogue unavailable. Open the source or try again.')}</p>${raw}`
  }finally{clearTimeout(timer)}
 }
 return {markup,open}
}
const api={create,distance,stationURL,geoURL,channels,scenes,bibliography,tensor};
if(typeof module!=='undefined'&&module.exports)module.exports=api;
else root.QuakeObservations=api
})(globalThis);
