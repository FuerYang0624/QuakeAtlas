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
function create({t,ic,esc,linkOut,eventURL}){
 const arrow=()=>ic('upRight',13);
 const jump=(url,label,desc='')=>linkOut(url,`<span>${esc(label)}${desc?'<small>'+esc(desc)+'</small>':''}</span>${arrow()}`,'archive-row');
 const files={
  'complete_inversion.fsp':['FSP',t('反演参数与子断层','Inversion & subfaults')],
  'basic_inversion.param':['PARAM',t('分段滑移参数','Segment parameters')],
  'FFM.geojson':['GeoJSON',t('子断层位置与滑移','Slip polygons')],
  'moment_rate.mr':['MR',t('矩率时间序列','Moment rate')],
  'surface_deformation.disp':['DISP',t('预测地表位移','Predicted displacements')],
  'CMTSOLUTION':['CMTSOLUTION',t('子源矩张量','Subsource tensors')],
  'resampled_interferograms.zip':['ZIP',t('降采样干涉图','Resampled interferograms')],
  'fits.zip':['ZIP',t('拟合结果','Model fits')],
  'waveplots.zip':['ZIP',t('波形拟合图','Waveform fits')],
  'coulomb.inp':['INP',t('库仑应力计算输入','Coulomb input')],
  'slip.png':['PNG',t('滑移分布图','Slip map')],
  'moment_rate.png':['PNG',t('矩率原图','Original rate plot')]
 };
 function rateFigure(r){
  if(!r?.trace?.length||!r.end)return '';
  const n=r.trace.length,pos=s=>(260*s/r.end).toFixed(2),points=r.trace.map((v,i)=>((i+.5)*260/n).toFixed(1)+','+(59-v*.055).toFixed(2)).join(' ');
  const label=t('相对矩率','Relative moment rate');
  const short=val=>Number(val.toFixed(2))+' s';
  const description=t('累计地震矩从 5% 到 95%','5% to 95% of cumulative moment')+' · '+short(r.t5)+' – '+short(r.t95);
  return `<figure class="rate-plot"><figcaption>${label}<b>${t('峰值时刻','Peak at')} ${short(r.at)}</b></figcaption>
   <svg viewBox="0 0 260 62" role="img" aria-label="${esc(label+' · '+description)}"><rect x="${pos(r.t5)}" y="2" width="${pos(r.duration)}" height="57" fill="currentColor" opacity=".08"/>
   <polygon points="0,59 ${points} 260,59" fill="currentColor" opacity=".23"/>
   <polyline points="0,59 ${points} 260,59" fill="none" stroke="currentColor" stroke-linejoin="round" stroke-width="1.5"/>
   <line x1="0" x2="260" y1="59" y2="59" stroke="currentColor" opacity=".35"/>
   <line x1="${pos(r.at)}" x2="${pos(r.at)}" y1="3" y2="59" stroke="currentColor" stroke-dasharray="2 2"/></svg>
   <div class="rate-times"><span>0 s</span><span>${short(r.end)}</span></div>
   <small>${description} · <b>${short(r.duration)}</b></small>
   <small>${t('曲线按时间分箱，峰值时刻和 5%–95% 时段取自原序列。','Time-bin averages. Peak and percentiles from original samples.')}${r.header?'':t(' 旧版文件无表头，按秒和相对振幅绘制。',' Legacy headerless file. Time in seconds, relative amplitude.')}</small></figure>`
 }
 function modelFiles(e){
  const models=e.finiteModels;
  if(!models?.length)return '';
  const first=models[0],isOld=models.every(m=>m.archive);
  const title='USGS · '+(isOld?t('有限断层历史资料','Finite-fault archive'):t('有限断层反演','Finite-fault inversion'));
  const hint=isOld?t('原文件按目录分组','Original folders'):[
   models.length+' '+t('套模型','model'+(models.length===1?'':'s')),
   first.mw?'Mw '+first.mw.toFixed(2):'',
   first.segments?first.segments+' '+t('段断层','segment'+(first.segments===1?'':'s')):''
  ].filter(Boolean).join(' · ');
  const block=m=>{
   const base='https://earthquake.usgs.gov/'+(m.pdl?'pdl/products/urn:usgs-product:us:finite-fault:'+enc(m.code)+':'+m.version+'/contents/':'product/finite-fault/'+enc(m.code)+'/us/'+m.version+'/');
   const updated=new Date(m.version).toISOString().slice(0,16).replace('T',' ');
   const values=[
    [t('模型震级','Magnitude'),m.mw,'Mw'],[t('断层段','Segments'),m.segments,''],
    [t('最大滑移','Max. slip'),m.slip,'m'],[t('平均破裂速度','Mean rupture speed'),m.vr,'km/s'],
    [t('平均上升时间','Mean rise time'),m.rise,'s']
   ].filter(([,v])=>Number.isFinite(v));
   const names=m.files.map(name=>{
    if(!m.archive&&!Object.hasOwn(files,name))return '';
    if(m.archive&&!/^web[12]?\/[a-zA-Z0-9_-]+(?:\.(?:png|param|fsp|mr|disp|inp))?$/.test(name))return '';
    const [type,text]=m.archive?name.split('/'):files[name];
    return linkOut(base+name,`<span><b>${esc(type)}</b>${esc(text)}</span>${arrow()}`,'model-file')
   });
   return `<article class="one-model">
    <b>${esc(m.code)}</b><small>${t('产品更新于','Updated')} ${updated} UTC</small>
    ${values.length?`<dl>${values.map(([label,value,unit])=>`<div><dt>${label}</dt><dd>${unit==='Mw'?'Mw ':''}${Number(value.toFixed(2))}${unit==='Mw'?'':' '+unit}</dd></div>`).join('')}</dl>`:''}
    ${rateFigure(m.rate)}
    ${m.archive?`<small>${t('按原目录列出附件。不同目录可能对应不同断层面，.disp 为预测位移。','Files grouped by original folder. Planes may differ. A .disp file is modeled displacement.')}</small>`:''}
    <div class="model-downloads">${names.join('')}</div>
   </article>`
  };
  return `<details class="model-files"><summary><span>${title}<small>${hint} · ${t('查看与下载','Files')}</small></span>${ic('next',14)}</summary>
   <small>${t('滑移和矩率来自反演。地表位移是模型预测值，实测 GNSS 序列请在下方查询。','Inferred slip and moment rate. Displacement is a model prediction. GNSS observations are listed separately below.')}</small>
   ${models.length>1?`<small>${t('保留 USGS 发布的不同模型，请分别核对断层面。','Separate USGS solutions. Check the fault plane for each.')}</small>`:''}
   ${models.map(block).join('')}</details>`
 }
 function geoscope(h,geo,legacy){
  const host='https://geoscope.ipgp.fr';
  const original=jump(geo,'IPGP · GEOSCOPE',legacy?t('历史观测档案','Historical observations'):t('波形与震源资料 · 部分含 SCARDEC 解','Waveforms · SCARDEC where available'));
  const f=h.files;
  if(!f||!/^[a-z0-9][a-z0-9_-]{3,27}$/.test(h.id))return original;
  const y=h.t.slice(0,4);
  const dir='/seismes/events/'+y+'/'+h.id+'/',samples='/seismes/SEED/G/'+y+'/'+h.id;
  const zip=f.samples===samples+'.data.zip';
  const row=(key,type,label)=>{
   const path=f[key];
   if(!path)return '';
   if(key==='samples'?!zip&&path!==samples+'.seed.gz':
    !path.startsWith(dir)||!/^[a-zA-Z0-9_-][a-zA-Z0-9_.-]{0,172}\.(?:pdf|txt|jpg|html)$/.test(path.slice(dir.length)))return '';
   return linkOut(host+path,`<span><b>${esc(type)}</b>${esc(label)}</span>${arrow()}`,'model-file')
  };
  const data=row('samples',zip?'ZIP':'GZ',zip?t('miniSEED 波形与台站元数据','miniSEED & station metadata'):t('SEED 波形包','SEED waveforms'));
  const plots=row('plot',legacy?'PDF':'LHZ',t('垂直分量记录图','Vertical traces · PDF'));
  const segments=row('segments','TXT',t('台站与记录时段','Station and segment list'));
  const fit=row('map','SCARDEC',t('自动震源参数图','Automatic source solution'))+
   row('planes',t('节面','Planes'),t('两种可能的错动方向','Two nodal-plane interpretations'))+
   row('records','SCARDEC',t('反演所用记录','Records used for inversion'))+
   row('P','P / PP',t('观测与合成波形','Observed vs. synthetic'))+
   row('S','S / SS',t('观测与合成波形','Observed vs. synthetic'));
  const arrival=row('arrival',t('理论','Predicted'),t('各站震相到时','Phase arrivals'));
  if(!data&&!plots&&!segments&&!arrival&&!fit)return original;
  const label=data?t('台网波形','Waveforms'):t('震源资料','Source products');
  return `<details class="model-files geoscope-files"><summary><span>GEOSCOPE · ${label}
   <small>${esc(h.id)} · ${[data?(zip?'miniSEED':'SEED'):'',plots?t('记录图','Plots'):'',fit?'SCARDEC':''].filter(Boolean).join(' · ')}</small></span>${ic('next',14)}</summary>
   <div class="model-downloads">${data}${segments}${plots}${arrival}${fit}</div>
   <small>${data?t('文件由 IPGP 托管。使用前请核对实际台站、分量与缺测。理论到时和合成波形来自模型。','IPGP hosts these files. Verify channel coverage and data gaps. Predicted times and synthetics are model outputs.'):t('本页仅核到 IPGP 的震源资料，未核到可下载的台网波形包。图中的断层节面来自模型反演。','Source products only. No station waveform archive verified here. The nodal planes come from an inversion.')}</small>
   ${jump(geo,t('查看 IPGP 原始页面','IPGP event page'),h.t.slice(0,19).replace('T',' ')+' UTC')}</details>`
 }

 function sharedScenes(e,a){
  const others=a.shared.filter(i=>i!==e.id);
  if(!others.length)return '';
  const links=others.map(i=>`<a href="${esc(eventURL(i))}#observations">QA-${String(i).padStart(5,'0')}</a>`);
  return `<small class="units-caution">${t('与 ','Shared with ')}${links.join(' · ')}${t(' 共用一套资料。请按成像时段判断各次地震的贡献。','. Check acquisition windows before separating the events.')}</small>`;
 }
 function earthquakeOffsets(e){
  if(!e.nglOffsets?.length)return '';
  const root='https://geodesy.unr.edu/',versions=new Map(),rows=e.nglOffsets;
  for(const item of rows){
   if(!versions.has(item.date))versions.set(item.date,[]);
   versions.get(item.date).push(item)
  }
  const tableCount=rows.filter(v=>v.role==='table').length;
  const button=(v,title)=>linkOut(root+'news_items/'+v.file,`<span>${title}</span>${arrow()}`,'model-file');
  const cards=Array.from(versions,([day,batch])=>{
   const tab=batch.find(v=>v.role==='table'),fig=batch.find(v=>v.role!=='table');
   const combined=fig?.role==='combined',pair=fig?.role==='pair',network=fig?.role==='network';
   const heading=network?t('台站分布','Station coverage'):combined?t('两次地震合计位移','Combined displacement'):tab?t('同震位移表','Coseismic offsets'):t('水平位移图','Horizontal offsets');
   const peer=fig?.shared.filter(i=>i!==e.id).map(i=>`<a href="${esc(eventURL(i))}#observations">QA-${String(i).padStart(5,'0')}</a>`).join(' · ');
   const note=combined?t('与以下震例共用一张位移图，图上无法拆分两次破裂的贡献。','This figure combines both ruptures. It cannot resolve the individual contributions.'):
    pair?t('图上有两次地震。下面的表仅对应当前震例。','The map covers the doublet. The table belongs to this event alone.'):
    network?t('本图展示台站位置和数据可用情况，未给出同震位移。','This figure shows station availability. It provides no displacement measurements.'):
    day==='2025-09-07'&&tab?.file.includes('us6000qw60')?t('表格文件名标为 24hr，图件标为 5min。引用前请核对所用时间窗。','The file names specify 24hr for the table and 5min for the figure. Check the estimation windows.'):'';
   return `<article class="one-model">
    <b>${heading}</b> <small>${t('发布目录','Release folder')} · ${esc(day)}</small>
    ${tab?`<dl><div><dt>${t('台站','Stations')}</dt><dd>${tab.rows.toLocaleString()}</dd></div><div><dt>${t('表内最大水平位移','Largest horizontal offset')}</dt><dd>${tab.horizontalMM} mm · ${esc(tab.site)}</dd></div></dl>`:''}
    ${note?`<small class="units-caution">${note} ${peer||''}</small>`:''}
    <div class="model-downloads">${batch.map(v=>button(v,v.role==='table'?t('位移表 · TXT','Offsets · TXT'):v.role==='network'?t('台网图 · PNG','Network · PNG'):t('位移图 · PNG','Offsets · PNG'))).join('')}</div>
    </article>`
  });
  const detail=tableCount?t('同震位移','Coseismic offsets'):rows.every(v=>v.role==='network')?t('台网分布','Station coverage'):t('同震位移图','Coseismic maps');
  return `<details class="model-files national-model geo-desk ngl-offsets">
    <summary><span>NGL · GNSS ${detail}<small>${tableCount?tableCount+t(' 张表 · ',tableCount===1?' table · ':' tables · '):''}${rows.length-tableCount} ${t('幅图',rows.length-tableCount===1?'figure':'figures')}</small></span>${ic('next',14)}</summary>
    ${cards.join('')}
    ${tableCount?`<small>${t('表中东、北、上位移及各分量误差单位为米。这里由东、北分量计算每站的水平位移，取表内最大值。地表位移和断层滑动量是不同的物理量。','East, north, up and component errors are in metres. The displayed peak is the largest horizontal station offset, calculated from east and north. Fault slip is a separate quantity.')}</small>`:''}
    <small>${linkOut(root,'Nevada Geodetic Laboratory')} · ${linkOut('https://doi.org/10.1029/2018EO104623','Blewitt et al. (2018)')} · ${t('请同时引用原台站资料。','Also cite the original station data.')}</small>
  </details>`
 }
 function gsi(e){
  if(!e.gsi?.length)return '';
  const cards=e.gsi.map(a=>{
   const home='https://research-opendata.gsi.go.jp/tech_data/'+a.code+'/';
   const original=home+a.code+'-lp.html',doc=home+'download-e.html';
   const button=(url,name)=>linkOut(url,`<span>${name}</span>${arrow()}`,'model-file');
   return `<article class="one-model">
    <b>${esc(t(a.title,a.original))}</b>
    <small>${esc(a.types)} · ${esc(a.code)}</small>
    <p>${esc(t(a.zh,a.en))}</p>${sharedScenes(e,a)}
    ${a.doi?`<small>DOI · ${linkOut('https://doi.org/'+a.doi,esc(a.doi))}</small>`:''}
    <div class="model-downloads">${button(original,t('原始说明','Description'))}
    ${a.direct?button(doc,t('使用条件与文件','Terms & files')+' · '+a.files):''}</div></article>`
  });
  return `<details class="model-files national-model geo-desk gsi-files"><summary><span>${t('日本国土地理院 · GSI','Geospatial Information Authority of Japan')}
    <small>${t('大地测量资料','Geodetic releases')} · ${cards.length}</small></span>${ic('next',14)}</summary>${cards.join('')}</details>`;
 }
 function response(e){
  if(!e.aria?.length)return '';
  const names={docs:t('说明与图件','Documentation & figures'),gnss:t('GPS 位置与偏移','GPS positions & offsets'),sar:t('雷达形变与干涉产品','Displacement & interferometry'),offset:t('像素偏移','Pixel offsets'),map:t('干涉图与浏览图','Interferograms & maps'),aux:t('几何、相关性与辅助量','Geometry, correlation & support')};
  const size=n=>n<1e3?n+' B':n<1e6?Math.ceil(n/1000)+' kB':n<1e9?(n/1e6).toFixed(1)+' MB':(n/1e9).toFixed(2)+' GB';
  const projects=new Set(),counts={};
  const cards=e.aria.map(a=>{
   const home='https://aria-share.jpl.nasa.gov/'+a.code;
   const groups={};
   for(const [path,n,kind] of a.files){
    const pieces=path.split('/'),file=pieces.at(-1);
    const uri=home+pieces.map(enc).join('/');
    const sensor=/nisar/i.test(path)?'NISAR':/alos[-_]?2/i.test(path)?'ALOS-2':/(?:sentinel[-_ ]?1|\bS1[A-B]?[_-]|_S1_)/i.test(path)?'Sentinel-1':kind==='gnss'?'GPS':'';
    if(sensor)projects.add(sensor);
    const flag=/SRL-Data_Mine/.test(path)?'SRL':/urgent.response/i.test(path)?t('应急','Rapid'):'';
    const extra=[flag,sensor,/\bcm\b|[-_]cm[-_.]/i.test(file)?'cm':/[_-]m[_\.-]/i.test(file)?'m':'',size(n)].filter(Boolean);
    counts[kind]=(counts[kind]||0)+1;
    const detail=pieces.length>1?`<small>${esc(pieces.slice(0,-1).join(' / '))}</small>`:'';
    const body=`<span><b>${esc(file)}</b>${detail}<small>${esc(extra.join(' · '))}</small></span>${arrow()}`;
    (groups[kind]??=[]).push(linkOut(uri,body,'response-file'));
   }
   const files=Object.keys(names).filter(k=>groups[k]).map(k=>`<details class="response-list" data-type="${k}">
    <summary><span>${names[k]} · ${groups[k].length}</span>${ic('next',12)}</summary>
    <div>${groups[k].join('')}</div></details>`).join('');
   const revision=a.files.some(([s])=>s.includes('SRL-Data_Mine/'));
   return `<article class="one-model">
     <b>${linkOut(home,esc(a.code.slice(0,-1))+' '+arrow())}</b>
     ${a.automatic?`<small>${t('按 COSEIS 产品编号核对','Matched via COSEIS product ID')}</small>`:''}
     ${sharedScenes(e,a)}
     ${revision?`<small class="units-caution">${t('建议优先查看 SRL-Data_Mine 中的更新版。应急版可能含解缠误差。','Prefer the updated SRL-Data_Mine release. Urgent products may contain unwrapping errors.')}</small>`:''}
     ${files}</article>`;
  });
  const n=Object.entries(counts).reduce((s,[k,v])=>s+(k==='docs'?0:v),0);
  return `<details class="model-files national-model geo-desk response-files"><summary><span>NASA JPL · ARIA
   <small>${[...projects].map(esc).join(' · ')||t('应急观测','Response archive')} · ${n} ${t('个数据文件','data files')}</small></span>${ic('next',14)}</summary>
   <p class="caption">${t('应急产品可能更新。单位据文件名标注，正负号、参考点和相位单位以原站说明为准。请区分位移、相关性和视线方向分量。','Rapid products may change. Unit hints come from file names. Check the documentation for sign, reference and phase conventions. Distinguish displacements, correlation and look vectors.')}</p>
   ${cards.join('')}</details>`;
 }

 function coseis(e){
  const frames=e.coseis;
  if(!frames?.length)return '';
  const home='https://aria-share.jpl.nasa.gov/COSEIS-ONE_STOP_SHOP/';
  const names={mainshock:t('主震','Mainshock'),'doublet partner':t('双震之一','Doublet partner'),aftershock:t('余震','Aftershock'),foreshock:t('前震','Foreshock')};
  const eventRef=([i,role])=>{
   const text=names[role]+' · QA-'+String(i).padStart(5,'0');
   return i===e.id?'<strong>'+esc(text)+'</strong>':`<a href="${esc(eventURL(i))}#observations">${esc(text)}</a>`;
  };
  const shared=frames.filter(v=>v.total>1).length;
  const size=n=>!n?'':n>=1e9?' · '+(n/1e9).toFixed(2)+' GB':' · '+Math.ceil(n/1e6)+' MB';
  const card=v=>{
   const id=v.name,base=home+(v.release==='urgent'?'URGENT_RESPONSE/':'HISTORIC_EVENTS/')+v.directory+'/'+id+'/'+id;
   const track=v.optical?'Sentinel-2 · '+t('光学偏移','Optical offsets')+' · '+v.resolution+' m':'Sentinel-1 · '+t(v.orbit==='A'?'升轨':'降轨',v.orbit==='A'?'Ascending':'Descending')+' '+v.orbit+String(v.track).padStart(3,'0');
   const when=v.optical?t('前期 ','Before ')+v.pre+' – '+v.optical[0]+'<br>'+t('后期 ','After ')+v.optical[1]+' – '+v.post:v.pre+' → '+v.post;
   const file=(ext,type,title)=>linkOut(base+ext,`<span><b>${type}</b>${esc(title)}</span>${arrow()}`,'model-file');
   return `<article class="one-model"><b>${esc(track)}</b>${v.release==='urgent'?` <small>${t('应急发布','Rapid response')}</small>`:''}
    <small>${when}</small>
    ${v.total>1?`<small>${t('共涉及 ','Spans ')}${v.total}${t(' 场地震',' events')} · ${v.shared.map(eventRef).join(' / ')}</small>`:''}
    <div class="model-downloads">
     ${v.preview?file('.png','PNG',t('先看预览','Preview')):''}
     ${file('.nc','NetCDF',t('数据文件','Data file')+size(v.bytes))}
    </div></article>`;
  };
  const list=[...frames].sort((a,b)=>Number(!!a.optical)-Number(!!b.optical)||a.post.localeCompare(b.post)||a.name.localeCompare(b.name));
  return `<details class="model-files national-model coseis-files"><summary><span>NASA JPL · COSEIS
   <small>${[frames.some(v=>!v.optical)?t('雷达','Radar')+' '+frames.filter(v=>!v.optical).length:'',frames.some(v=>v.optical)?t('光学','Optical')+' '+frames.filter(v=>v.optical).length:'',shared?t('跨震例','Shared')+' '+shared:''].filter(Boolean).join(' · ')}</small></span>${ic('next',14)}</summary>
   <p class="caption">${t('日期为影像采集日或合成时段。雷达给出视线向位移，光学产品给出水平偏移。','Dates refer to acquisitions or composite windows. Radar measures line-of-sight displacement, optical products measure horizontal offsets.')}</p>
   ${shared?`<small class="units-caution">${t('部分影像覆盖多次地震，不能把全部形变归给一场。震序关系沿用 JPL 标注。','Some frames span several events. Displacement cannot be attributed to one event alone. Roles follow JPL.')}</small>`:''}
   ${list.map(card).join('')}
   <small>${linkOut(home+'catalog.json',t('核对 ARIA 原始目录 ↗','ARIA source catalogue ↗'))}</small></details>`;
 }
 function esm(v){
  if(!v)return '';
  const id=enc(v.id),url='https://esm-db.eu/',link=(src,type,label)=>linkOut(url+src,`<span><b>${esc(type)}</b>${esc(label)}</span>${arrow()}`,'model-file');
  const nets=Object.entries(v.networks).sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]));
  const label=t('强震动台站','Strong-motion stations');
  const stamp=v.t.slice(0,19).replace('T',' ');
  return `<details class="model-files national-model esm-stations"><summary><span>ESM · ${label}
    <small>${t(v.stations+' 个台站 · '+nets.length+' 个台网',v.stations+' stations · '+nets.length+' networks')}</small></span>${ic('next',14)}</summary>
    <article class="one-model">
     <b>${esc(v.id)}</b><small>${esc(stamp)} UTC · ${esc('M'+v.scale.slice(1))} ${Number(v.m).toFixed(2)}</small>
     <div class="model-downloads">
      ${link('esmws/flatfile/1/query?eventid='+id+'&include-fields=ESM_event_id,network_code,station_code,st_latitude,st_longitude','CSV',t('台站代码与经纬度','Station coordinates'))}
      ${link('fdsnws/event/1/query?eventid='+id+'&format=text','TXT',t('核对震源参数','Check origin'))}
     </div>
     <small>${t('各台网台站数','Stations by network')} · ${nets.map(([code,n])=>esc(code)+' '+n).join(' · ')}</small>
     <small>${t('按公开表的台网与台站代码去重。台站数不代表可下载波形数。','Unique network and station pairs in the public table. Waveform access varies.')} ${linkOut('https://doi.org/10.13127/esm.3','ESM 3.0 ↗')} · ${esc(v.checked.slice(0,10))}</small>
    </article>
   </details>`;
 }
 function regional(e){
  const link=(url,type,label)=>linkOut(url,`<span><b>${esc(type)}</b>${esc(label)}</span>${arrow()}`,'model-file');
  if(e.nied?.length){
   const count=e.nied.filter(v=>v.file).length;
   const card=v=>{
    const curved=v.path==='Kumamoto_20160416/inversion/';
    const heading=v.path.endsWith('inversion_rp/')?t('矩形断层模型','Rectangular fault'):curved?t('曲面断层模型','Curved fault'):t('震源过程','Source process');
    return `<article class="one-model">
     <b>${heading}</b><small>${new Date(Date.parse(v.t)+32400000).toISOString().slice(0,16).replace('T',' ')} JST · Mj ${v.m.toFixed(1)}</small>
     <div class="model-downloads">
      ${link('https://www.kyoshin.bosai.go.jp/ja/inversion/'+v.path,'NIED',t('反演说明与图件（日文）','Analysis and figures (JA)'))}
      ${v.file?link('https://www.kyoshin.bosai.go.jp/ja/inversion/','TXT',t('原站下载 · 需注册','Registered access')):''}
     </div>
     <small>${v.file?esc(v.file):t('原站本条未列出数字模型文件。','No digital file listed for this solution.')}</small>
    </article>`
   };
   return `<details class="model-files national-model nied-model"><summary><span>NIED · ${t('强震波形反演','Strong-motion inversion')}<small>${e.nied.length} ${t('份说明','reports')} · ${count?count+' '+t('个模型文件','model files'):t('图文资料','Report only')}</small></span>${ic('next',14)}</summary>
    <small>${t('基于日本 K-NET、KiK-net 等强震记录。Mj 为日本气象厅震级。','Based on Japanese strong-motion networks including K-NET and KiK-net. Mj is JMA magnitude.')}</small>
    ${e.nied.map(card).join('')}
    ${count?`<small>${t('引用模型数据','Cite digital models')} · ${linkOut('https://doi.org/10.17598/NIED.0031','10.17598/NIED.0031')}</small>`:''}
   </details>`
  }
  if(!e.nzSlip?.length)return '';
  const card=m=>{
   const src='https://raw.githubusercontent.com/GeoNet/data/'+m.rev+'/'+m.folder;
   const labels={csv:t('子断层表','Subfaults'),fsp:t('断层参数','Finite source'),mat:'MATLAB',png:t('模型图','Figure'),meta:t('来源与参考文献','References')};
   const files=Object.entries(labels).filter(([k])=>m.files[k]&&
     (k!=='png'||m.files[k][0].toLowerCase().includes(m.origins[0].id.toLowerCase())))
     .map(([k,label])=>link(src+m.files[k][0],k.toUpperCase(),label));
   const branch=/\/Model([A-Z])\/$/.exec(m.folder);
   const heading=m.title.replace(/\.\(/g,'. (').replace('unpublished',t('未发表','unpublished'));
   return `<article class="one-model">
    <b>${esc(heading)}${branch?' · '+t('模型 ','Model ')+esc(branch[1]):''}</b>
    <small>${t('GeoNet 事件','GeoNet event')} · ${m.origins.map(o=>linkOut('https://www.geonet.org.nz/earthquake/'+o.id,esc(o.id))).join(' / ')}</small>
    ${m.origins.length>1?`<small>${t('这套模型对应多场地震。不能把全部滑动归给其中一场。','One joint model for multiple earthquakes. Slip cannot be attributed to any one event.')}</small>`:''}
    <dl><div><dt>${t('模型震级','Model')}</dt><dd>Mw ${m.mw}</dd></div>
     <div><dt>${t('子断层','Patches')}</dt><dd>${m.patches.toLocaleString('en-US')}</dd></div>
     ${m.peak?`<div><dt>${t('最大滑动','Peak slip')}</dt><dd>${Number(m.peak.toFixed(2))} m</dd></div>`:''}</dl>
    ${m.unitsPending?`<small class="units-caution">${t('原表深度量级或列单位有疑点。使用前请对照 FSP 和论文，暂不显示滑动峰值。','The CSV depth scale or column units need checking. Compare the FSP and paper before use. Peak slip withheld.')}</small>`:''}
    <div class="model-downloads">${files.join('')}${link('https://github.com/GeoNet/data/tree/'+m.rev+'/'+m.folder,'GitHub',t('该版目录','Model folder'))}</div>
   </article>`
  };
  return `<details class="model-files national-model nz-model"><summary><span>GeoNet · ${t('断层滑动模型','Fault slip models')}<small>${e.nzSlip.length} ${t('套反演结果 · 查看文件','solutions · View files')}</small></span>${ic('next',14)}</summary>
   <small>${t('峰值按模型各子断层的滑动量统计。实测地表位移请另查 GNSS。','Peak slip is calculated across modeled subfaults. See GNSS for observed surface displacement.')}</small>
   ${e.nzSlip.map(card).join('')}
   <small>${linkOut('https://www.geonet.org.nz/policy',t('引用与使用条款','Citation and terms'))} · New Zealand GeoNet, NHC, Earth Sciences NZ, LINZ, NEMA, MBIE</small>
  </details>`
 }
 function markup(e,local=''){
  const g=e.gfz,c=e.gcmt,i=e.isc,h=e.geoscope;
  const legacy=h&&h.t.slice(0,4)<'2014';
  const geo=h&&'https://geoscope.ipgp.fr/'+(legacy?'seismes/events/'+h.t.slice(0,4)+'/'+enc(h.id)+'/event.html':'index.php/en/catalog/earthquake-description?seis='+enc(h.id));
  const ref=g?'https://geofon.gfz.de/eqinfo/event.php?id='+enc(g.id):'';
  return `<section class="summary-block resources" id="observations"><h2>${t('观测与震源资料','Observations & sources')}</h2>
  ${earthquakeOffsets(e)}
  ${gsi(e)}
  ${response(e)}
  ${coseis(e)}
  ${regional(e)}
  ${esm(e.esm)}
  ${modelFiles(e)}
  ${e.comet?jump('https://comet.nerc.ac.uk/earthquakes/'+enc(e.comet)+'.html','COMET · LiCSAR',t('雷达响应页面，需核对同震干涉图是否可用','InSAR response page. Verify interferogram dates and availability.')):''}
  ${g?jump(ref+(g.mt?'#mt':''),'GFZ · '+(g.mt?t('震源机制','Focal mechanism'):t('目录解','Bulletin')),g.id+' · '+g.type+' '+g.m+' · '+g.z+' km'):''}
  ${c?jump(tensor(c),'Global CMT · '+t('查看当日解','Daily solutions'),c.id+' · '+t('矩心深度 ','Centroid depth ')+c.center[2]+' km'):''}
  ${h?geoscope(h,geo,legacy):''}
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
