"use strict";
// Data and definitions: Vera, Tilmann & Saul, https://doi.org/10.5281/zenodo.10495468
// Preserve simultaneous maxima. Connecting them in order would imply a fictitious path.
window.QuakeImaging=({t,ic,esc,download,linkOut,eventURL,abbr,base})=>{
 const f=x=>Number(x.toFixed(2)),rad=Math.PI/180;
 function project([lon,lat,time,rel],o){
  // Spherical azimuthal equidistant, centred on the origin in the authors' S2.
  const a=o.lat*rad,b=lat*rad,d=(lon-o.lon)*rad;
  const east=Math.cos(b)*Math.sin(d),north=Math.cos(a)*Math.sin(b)-Math.sin(a)*Math.cos(b)*Math.cos(d);
  const h=Math.hypot(east,north),c=Math.atan2(h,Math.sin(a)*Math.sin(b)+Math.cos(a)*Math.cos(b)*Math.cos(d));
  const k=h>1e-12?6371*c/h:6371;
  return {time,lon,lat,east:f(east*k),north:f(north*k),rel}
 }
 const circle=(x,y,r,attr)=>`<circle cx="${f(x)}" cy="${f(y)}" r="${f(r)}" ${attr}/>`;
 const axis=(x,y,s,anchor='middle')=>`<text x="${f(x)}" y="${f(y)}" text-anchor="${anchor}">${s}</text>`;
 function thermal(a){
  const stops=[[24,79,146],[18,149,155],[233,159,47],[192,54,40]],b=a*3,i=Math.min(Math.floor(b),2);
  return 'rgb('+stops[i].map((v,k)=>Math.round(v+(b-i)*(stops[i+1][k]-v))).join(',')+')'
 }
 function renderMap(o,pts){
  const es=pts.map(p=>p.east),ns=pts.map(p=>p.north);
  const west=Math.min(0,...es),east=Math.max(0,...es),north=Math.max(0,...ns),south=Math.min(0,...ns);
  const span=Math.max(20,east-west,north-south)*1.2,scale=238/span,midE=(west+east)/2,midN=(north+south)/2;
  const x=e=>164+(e-midE)*scale,y=n=>133-(n-midN)*scale;
  const step=[2,5,10,20,25,50,100,200,250,500].find(d=>span/d<=6.4)||1000;
  const ticks=m=>Array.from({length:7},(_,i)=>step*(Math.ceil((m-span*.5)/step)+i)).filter(a=>a<=m+span*.5);
  const axisLabels=t('东向距离 / km','East / km');
  const graph=`<svg viewBox="0 0 312 295" role="img" aria-label="${t('短周期辐射峰值平面位置，向右为东，向上为北','Locations of short-period radiation maxima, east right and north up')}">
    <rect x="45" y="14" width="238" height="238" rx="2" fill="#fbfcfc" stroke="#d8e0e5"/>
    ${ticks(midE).map(n=>`<path class="grid" d="M${f(x(n))} 14v238"/>${axis(x(n),268,n)}`).join('')}
    ${ticks(midN).map(n=>`<path class="grid" d="M45 ${f(y(n))}h238"/>${axis(38,y(n)+4,n,'end')}`).join('')}
    <g transform="translate(10 133) rotate(-90)">${axis(0,0,t('北向 / km','North / km'))}</g>${axis(164,288,axisLabels)}
    ${pts.map(p=>circle(x(p.east),y(p.north),2+3.7*Math.sqrt(p.rel),`fill="${thermal(p.time/o.duration)}" fill-opacity=".81" stroke="white" stroke-width=".6"`)).join('')}
    <path transform="translate(${f(x(0))} ${f(y(0))})" d="M0 -7L1.9 -2.2L7 -2.2L3.1 1L4.5 6L0 3.1L-4.5 6L-3.1 1L-7 -2.2L-1.9 -2.2Z" fill="#112f41" stroke="white"/>
    <g data-rings></g></svg>`;
  return {graph,x,y}
 }
 function renderCurve(o,full=false){
  const first=o.curve[0][0],last=o.curve.at(-1)[0],d=Math.max(o.duration,o.auto);
  const end=full||last<=2*d?last:Math.ceil(1.3*d/5)*5,limited=last>2*d;
  const x=s=>29+268*(s-first)/(end-first),y=r=>133-112*r;
  const path=o.curve.filter(p=>p[0]<=end).map(([s,r],i)=>(i?'L':'M')+f(x(s))+' '+f(y(r))).join('');
  const step=[5,10,20,25,50,100,200].find(d=>end/d<=5)||250;
  const ticks=Array.from({length:6},(_,i)=>step*i).filter(d=>d<=end);
  return {x,y,limited,end,graph:`<svg viewBox="0 0 312 174" data-curve role="img" aria-label="${t('归一化短周期辐射能量随时间的变化','Normalised short-period energy versus time')}">
    ${[0,.5,1].map(r=>`<path class="grid" d="M29 ${f(y(r))}h268"/>${axis(23,y(r)+4,r,'end')}`).join('')}
    ${ticks.map(s=>axis(x(s),149,s)).join('')}${axis(164,168,t('时间 / s','Time / s'))}
    <path d="${path} L297 133 L29 133 Z" fill="#dae7ff"/><path d="${path}" stroke="#2453ce" stroke-width="1.7" fill="none"/>
    <path d="M${f(x(o.duration))} 14V133" stroke="#284965" stroke-width="1.4"/>
    ${o.auto<=end?`<path d="M${f(x(o.auto))} 14V133" stroke="#a74222" stroke-dasharray="4 3" stroke-width="1.5"/>`:''}
    <path data-line d="" stroke="#122a3a" opacity=".65"/>${circle(0,0,4.5,'data-spot fill="#122a3a" stroke="white" stroke-width="1.5"')}
    </svg>`}
 }
 function markup(o,id){
  if(!o)return '';
  return `<details id="imaging" class="reading-route bp-view" ${location.hash==='#imaging'?'open':''}>
   <summary><span>${ic('waves',16)} ${t('反投影图解','Back-projection')}</span><strong>${t('短周期辐射如何迁移？','How did short-period radiation migrate?')}</strong>${ic('chevron',16)}</summary>
   <div class="bp-body"><p class="bp-kicker">Vera, Tilmann &amp; Saul · JGR 2024  /  ${t('样本','Sample')} ${o.sample} · 0.5–2 Hz · ${o.phase.replace(',',' + ')}</p>
   ${o.sample===45?`<p class="bp-note">${t('这是一个覆盖双震的 300 秒时间窗。起点接近 USGS 第一震，约 145 秒后又发生第二震。两者的辐射可能叠加。','One 300 s window spans two earthquakes about 145 s apart. The initial time is close to the first USGS origin. Radiation may overlap.')} <a href="${eventURL(2283)}">${t('查看第二震','Second event')} ↗</a></p>`:''}
   ${o.directory?`<details class="bp-note"><summary>${t('原档时刻有出入，已核对 · 查看说明','Archive time discrepancy · See checks')}</summary><p>${t('原表 S2 记为','S2 gives')} ${esc(o.reported)} · ${t('S1 文件名时间','S1 filename')} ${esc(o.directory.slice(8,10))}:${esc(o.directory.slice(10,12))} UTC. ${t('已对照震中和台网时刻。横轴从作者给定的零时刻起算。','Match checked against location and agency time. The plots retain the study’s relative times.')}</p></details>`:''}
   <div data-figures></div>
   <div class="bp-read"><div><b>${t('辐射时刻','Elapsed time')}</b><output data-readout></output></div>
    <input type="range" min="0" max="${o.duration}" step="1" aria-label="${t('选择相对起始时刻的秒数','Select elapsed seconds')}">
    <p data-position></p></div>
   <p class="bp-explain">${t('拖动滑块，黑圈标出该秒的相干峰。颜色表示时间，圆点大小反映相对辐射能量。星号为作者使用的震中。短周期辐射能帮助追踪破裂，不能直接换算成断层滑动量。','Drag to highlight the semblance maxima at each second. Colour encodes time, size encodes relative energy and the star marks the study epicentre. The radiation pattern can constrain rupture propagation but does not measure fault slip.')}</p>
   <div class="bp-tools"><button data-csv>${ic('down',14)} ${t('导出逐秒数据','Export series')} · CSV</button><button data-act="share" data-link="${eventURL(id)}#imaging">${ic('share',14)} ${t('复制图解链接','Share plot')}</button>
   <a href="${base('?scope=all&method=bp-figure')}">${t('全部 56 场','All 56 events')} ${ic('arrow',14)}</a></div>
   <div class="bp-credit">${linkOut('https://doi.org/10.1029/2023JB027260',t('论文原文','Article'))} · ${linkOut('https://doi.org/10.5281/zenodo.10495468','Zenodo S1–S3')} · ${linkOut('https://creativecommons.org/licenses/by/4.0/','CC BY 4.0')} · ${t('本站重绘，等距方位投影，单位千米。','Replotted here in local azimuthal equidistant coordinates (km).')}</div>
   </div></details>`
 }
 function csv(o,pts){
  const rows=['data_doi,authors,license,sample,usgs_id,seconds,series_relative_energy,longitude_deg,latitude_deg,east_km,north_km,peak_relative_energy,manual_end_s,auto_end_s'];
  for(const [s,r] of o.curve){
   const group=pts.filter(p=>p.time===s);
   if(!group.length)group.push(null);
   for(const p of group)rows.push(['10.5281/zenodo.10495468','Vera Tilmann Saul','CC BY 4.0',o.sample,o.key,s,r,p?.lon,p?.lat,p?.east,p?.north,p?.rel,o.duration,o.auto].join(','))
  }
  return rows.join('\r\n')+'\r\n'
 }
 function attach(o,id){
  const el=document.querySelector('#imaging');if(!el||!o)return;
  function draw(){
   if(!el.open||el.querySelector('[data-curve]'))return;
   const pts=o.points.map(p=>project(p,o)),map=renderMap(o,pts);
   let curve=renderCurve(o),full=false;
   const find=q=>el.querySelector(q),times=[...new Set(pts.map(p=>p.time))];
   const series=new Map(o.curve);
   find('[data-figures]').innerHTML=`<div><h3>${t('辐射位置','Radiation maxima')}</h3>${map.graph}
    <div class="bp-legend"><span>0 s</span><i></i><span>${o.duration} s</span></div></div>
    <div><h3>${t('归一化辐射能量','Normalised energy')}</h3> <div data-canvas>${curve.graph}</div>
    ${curve.limited?`<button type="button" data-view-toggle aria-pressed="false"></button>`:''}
    <div class="bp-values"><span>${t('人工判定终点','Visual end')}<b>${o.duration} s</b></span>
    <span>${t('自动判定终点','Automatic end')}<b>${o.auto} s</b></span>
    <span>${t('短周期破裂长度','Short-period length')}<b>${o.length} km</b></span></div></div>`;
   const range=find('input'),readout=find('[data-readout]'),loc=find('[data-position]');
   function setTime(s){
    const near=times.reduce((b,a)=>Math.abs(a-s)<Math.abs(b-s)?a:b);
    const show=pts.filter(p=>p.time===near),v=series.get(near);
    range.value=String(near);
    readout.textContent=near+' s  ·  '+t('相对能量 ','Relative energy ')+v.toFixed(3);
    const distance=(k,neg,pos)=>(k<0?neg:pos)+' '+Math.abs(k).toFixed(1)+' km';
    loc.textContent=show.map(p=>distance(p.east,t('向西','W'),t('向东','E'))+'   '+distance(p.north,t('向南','S'),t('向北','N'))).join('   /   ');
    find('[data-rings]').innerHTML=show.map(p=>circle(map.x(p.east),map.y(p.north),7.2,'stroke="#102638" stroke-width="2" fill="none"')).join('');
    find('[data-spot]').setAttribute('cx',curve.x(near));find('[data-spot]').setAttribute('cy',curve.y(v));
    find('[data-line]').setAttribute('d',`M${f(curve.x(near))} 15V133`);
    range.setAttribute('aria-valuetext',readout.textContent)
   }
   setTime(times.reduce((b,a)=>series.get(a)>series.get(b)?a:b));
   range.addEventListener('input',()=>setTime(Number(range.value)));
   const toggle=find('[data-view-toggle]');
   const setScaleLabel=()=>{
    toggle.textContent=full?t('完整曲线 · 放大破裂时段','Full series · Zoom to rupture'):t('显示至 '+curve.end+' s · 看全程','To '+curve.end+' s · Full series');
    toggle.setAttribute('aria-pressed',String(full))
   };
   if(toggle){
    setScaleLabel();
    toggle.addEventListener('click',()=>{
     full=!full;curve=renderCurve(o,full);find('[data-canvas]').innerHTML=curve.graph;
     setScaleLabel();setTime(Number(range.value))
    })
   }
   find('[data-canvas]').addEventListener('click',e=>{
    const r=find('[data-curve]').getBoundingClientRect(),x=312*(e.clientX-r.x)/r.width;
    setTime((x-curve.x(0))/(curve.x(1)-curve.x(0)))
   });
   find('[data-csv]').addEventListener('click',()=>download(abbr(id)+'-Vera2024.csv',csv(o,pts),'text/csv'))
  }
  el.addEventListener('toggle',draw);draw()
 }
 return {markup,attach}
};
