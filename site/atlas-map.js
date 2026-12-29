"use strict";
// Spherical Mercator with a Pacific-centred overview. The view wraps at the antimeridian and stops
// at the poles. The horizontal scale is local to the centre latitude.
(() => {
 const clamp=(x,lo,hi)=>Math.max(lo,Math.min(hi,x));
 const wrap=x=>((x+180)%360+360)%360-180;
 const rank=e=>e.m+.30*Math.log1p((e.k.article||0)+(e.k.preprint||0));
 const deg=Math.PI/180;
 const northing=lat=>Math.asinh(Math.tan(clamp(lat,-89.99,89.99)*deg))/deg;
 const latitude=y=>Math.atan(Math.sinh(y*deg))/deg;
 function camera(w,h,lon,lat,zoom){
   const sx=w/360*zoom;
   const y0=clamp(northing(lat),Math.min(0,-180+h/(2*sx)),Math.max(0,180-h/(2*sx)));
   lon=wrap(lon);lat=latitude(y0);
   const pixel=phi=>h/2+(y0-northing(phi))*sx;
   const geo=y=>latitude(y0-(y-h/2)/sx);
   return {lon,lat,sx,zoom,pixel,geo,
     point:(x,y)=>[w/2+wrap(x-lon)*sx,pixel(y)],
     position:(x,y)=>[wrap(lon+(x-w/2)/sx),geo(y)]
   };
 }
 function zoomAbout(view,w,h,x,y,z){
   const scale=w/360*z;
   const [lon,lat]=view.position(x,y);
   return camera(w,h,lon-(x-w/2)/scale,latitude(northing(lat)+(y-h/2)/scale),z)
 }
 function boundaries(text){
   const lines=[];
   let line=[];
   for(const row of text.split('\n')){
     if(!row||row.startsWith('#'))continue;
     if(row.startsWith('>')){
       if(line.length>1)lines.push(line);
       line=[];continue
     }
     const p=row.trim().split(/\s+/).map(Number);
     if(p.length===2&&p.every(Number.isFinite))line.push(p)
   }
   if(line.length>1)lines.push(line);
   return lines;
 }
 function spaced(candidates,w,h,ctx,zoom,title,protectedArea,showNames=true){
   const boxes=[...protectedArea],shown=[];
   const count=clamp(Math.floor(w*h/(58500/(1+Math.log2(zoom)*.44))),3,86);
   const size=w<560?11:12;
   ctx.font='600 '+size+'px Manrope,"PingFang SC",system-ui,sans-serif';
   const keyPoints=candidates.filter(p=>p.hot||p.e.m>=7);
   for(const p of candidates){
     const {x,y,r,e,hot}=p;
     if(!hot&&(!showNames||((e.m<7.7-.80*Math.log2(zoom))&&rank(e)<8.15-.7*Math.log2(zoom))))continue;
     const name=title(e);
     const width=Math.min(w<560?152:202,Math.ceil(ctx.measureText(name).width)+48);
     const height=w<560?24:25,d=r+8;
     const spaces=[[d,-height/2],[-width-d,-height/2],[d,-height-d],[-d-width,-height-d],
       [d,d],[-width-d,d],[-width/2,-height-d],[-width/2,d]];
     // A long label can fit above a pair of nearby epicentres even if both sides are blocked.
     if(hot||w<560)for(const shift of [12-width,-12]){
       const a=clamp(x+shift,10,w-width-10)-x;
       spaces.push([a,-d-height],[a,d]);
     }
     let best=null;
     for(const [a,b] of spaces){
       const l=Math.round(x+a),t=Math.round(y+b),right=l+width,bottom=t+height;
       if(l<9||t<21||right>w-9||bottom>h-12)continue;
       if(boxes.some(f=>l<f.r+5&&right>f.l-5&&t<f.b+5&&bottom>f.t-5))continue;
       // Keep the other mainshock visible. At global scale retain the selected label
       // even if every placement would cover a lower priority marker.
       const occludes=keyPoints.some(q=>q!==p&&(hot||q.hot||rank(q.e)>rank(e))&&
         q.x+q.r+2>l&&q.x-q.r-2<right&&q.y+q.r+2>t&&q.y-q.r-2<bottom);
       if(occludes&&(!hot||best))continue;
       best={l,t,r:right,b:bottom};
       if(!occludes)break;
     }
     if(best){
       boxes.push(best);
       shown.push({...p,l:best.l,t:best.t,width,height});
     }
     if(shown.length>=count)break;
   }
   return shown;
 }
 // Store the camera and public layers only. Queries and user-specific filters
 // can identify someone’s work, so never serialize the whole navigation state.
 const publicLayers=['65','70','papers','tsunami'];
 function viewLink({lon,lat,zoom,chosen,mode,names,plates}){
   const round=(n,d)=>Number(n.toFixed(d));
   const fields=['map='+[round(lon,5),round(lat,5),round(zoom,4)].join(',')];
   if(Number.isSafeInteger(chosen)&&chosen>0)fields.push('locate='+chosen);
   if(publicLayers.includes(mode))fields.push('layer='+mode);
   if(plates)fields.push('plates=1');
   if(names===false)fields.push('labels=0');
   return '?'+fields.join('&')
 }
 function readView(params){
   const raw=params.get('map')||'';
   if(!/^-?\d{1,3}(\.\d{1,8})?,-?\d{1,2}(\.\d{1,8})?,\d{1,4}(\.\d{1,8})?$/.test(raw))return null;
   const [lon,lat,zoom]=raw.split(',').map(Number);
   if(Math.abs(lon)>180||Math.abs(lat)>85.052||zoom<1||zoom>2048)return null;
   const layer=params.get('layer');
   return {lon,lat,zoom,mode:publicLayers.includes(layer)?layer:'all',
     plates:params.get('plates')==='1',names:params.get('labels')!=='0'};
 }
 if(typeof module!=='undefined'&&module.exports){module.exports={camera,zoomAbout,wrap,spaced,boundaries,viewLink,readView};return}

 const credits='https://github.com/DOI-USGS/neic-finitefault/blob/main/pb2002_boundaries.gmt';
 let plates;
 function open({all,subset,filtering,selected,base,version,relief,label,t,esc,fmt,ic,abbr,eventURL,coord,match,showDialog,initial}){
   const inputHint=t('地名、日期或震例编号','Place, date or event ID');
   const share=t('复制地图链接，不含搜索文字和目录筛选','Copy map link without searches or catalogue filters');
   const opt=(val,name)=>`<option value="${val}">${name}</option>`;
   const tool=(cmd,icon,txt)=>`<button type="button" data-map="${cmd}" title="${txt}" aria-label="${txt}">${ic(icon,18)}</button>`;
   showDialog(`<header class="atlas-header">
     <h2 id="dialog-title">${ic('world',23)} ${t('震中分布','Earthquake atlas')}</h2>
     <label class="atlas-scope select"><span></span>${ic('chevron',15)}<select aria-label="${t('地图范围','Map events')}">
     ${opt('all',t('全部震例','All events'))}${opt('list',t('目录筛选','Filtered list'))}
     ${opt('65','M ≥ 6.5')}${opt('70','M ≥ 7.0')}${opt('papers',t('有论文','With papers'))}${opt('tsunami',t('海啸','Tsunamis'))}</select></label>
     <div class="layer-toggle">
      <button type="button" data-map="names" aria-pressed="true">${ic('pinpoint',15)}${t('震例标注','Labels')}</button>
      <button type="button" data-map="plates" aria-pressed="false">${ic('fault',15)}${t('板块边界','Plates')}</button>
     </div>
     <button type="button" class="atlas-share" data-act="map-share" title="${share}" aria-label="${share}">${ic('share',15)}<span>${t('复制地图链接','Copy map link')}</span></button></header>
     <div class="atlas-content"><div id="world-map">
       <canvas tabindex="0" role="application" aria-label="${t('交互地图，方向键平移，加减键缩放，Home 复位。右侧列表可逐条定位。','Keyboard map. Arrow keys to pan, plus and minus to zoom, Home to reset. The list also locates events.')}"></canvas>
       <div class="atlas-tags"></div><div class="atlas-pop" hidden></div>
       <div class="atlas-buttons">
         ${tool('in','plus',t('放大','Zoom in'))}${tool('out','minus',t('缩小','Zoom out'))}
         ${tool('reset','world',t('回到全球视野','Fit the world'))}
         ${tool('centre','pinpoint',t('定位所选震例','Centre selected event'))}
       </div>
       <div class="atlas-readout"><span class="map-coord"></span><span class="map-scale"></span></div>
       <div class="atlas-key"><i></i> 5 <i></i> 6.5 <i></i> 7 <i></i> 8+</div>
     </div><aside class="atlas-rail">
       <div class="atlas-find">${ic('search',17)}
         <input type="search" id="atlas-q" aria-label="${inputHint}" placeholder="${inputHint}" maxlength="110" autocomplete="off" enterkeyhint="search">
       </div>
       <div class="viewport-title"><strong></strong><span></span></div>
       <div class="atlas-list" role="region" aria-label="${t('图内震例','Map results')}"></div>
     </aside></div>
     <footer class="atlas-credit">
       <span class="atlas-gesture">${t('滚轮缩放，拖动平移，点标注查看文献','Scroll to zoom, drag to pan, open a label to read')}</span>
       <span><a href="https://www.generic-mapping-tools.org/remote-datasets/earth-relief.html" target="_blank" rel="noopener">GMT Earth Relief <span id="atlas-detail">6′</span></a>
       <span class="plate-source" hidden> · <a href="${credits}" target="_blank" rel="noopener">PB2002 · Bird (2003) / C. Heine</a> · <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener">CC BY 4.0</a></span></span>
     </footer>`,'map-modal');
   const el=document.getElementById('world-map');
   const dialog=el.closest('dialog');
   const $=s=>dialog.querySelector(s);
   const canvas=$('canvas'),ctx=canvas.getContext('2d',{alpha:false});
   const search=$('#atlas-q'),list=$('.atlas-list'),scope=$('.atlas-scope select');
   const names=$('.atlas-tags'),hint=$('.atlas-pop');
   const layer=name=>$('[data-map="'+name+'"]');
   const ctrl=new AbortController(),on=(node,type,f,extra={})=>node.addEventListener(type,f,{...extra,signal:ctrl.signal});
   const identified=new Map(all.map(e=>[e.i,e]));
   let w=0,h=0,view,frame,closed=false,cap=50,dragged=false;
   let showNames=initial?.names??true, showPlates=initial?.plates??false;
   let chosen=initial?.chosen||selected?.i||0,active=[],visible=[],candidates=[],query=[],lastKey='';
   let opacityTimer,textTimer,gesture=null,pointed=null;
   let mode=initial?.mode||(filtering&&subset.length?'list':'all');
   if(selected&&mode==='list'&&!subset.includes(selected))mode='all';
   scope.value=mode;search.value=initial?.q||'';
   const moves=new Map(),tiles=new Map(),pending=new Set();
   function paint(){if(!closed&&!frame)frame=requestAnimationFrame(render)}
   function mark(node,state){node.setAttribute('aria-pressed',String(state))}
   function groups(){
     const accept={list:null,'65':e=>e.m>=6.5,'70':e=>e.m>=7,papers:e=>e.k.article||e.k.preprint,tsunami:e=>e.w||e.g.tsunami};
     active=mode==='list'?subset:accept[mode]?all.filter(accept[mode]):all;
     active=active.slice().sort((a,b)=>rank(b)-rank(a)||b.d.localeCompare(a.d)||b.i-a.i);
     $('.atlas-scope span').textContent=scope.selectedOptions[0].textContent+' · '+fmt(active.length);
     if(!active.includes(identified.get(chosen)))chosen=0;
     cap=50;find();paint()
   }
   function find(){
     const q=search.value.trim();
     // A place lookup is global. It should find a record even off screen
     // and even if the visible list currently has a narrower scope.
     query=q?all.filter(match(q)).sort((a,b)=>rank(b)-rank(a)||b.d.localeCompare(a.d)):[];
     cap=50;list.scrollTop=0;updateList();
   }
   function updateList(){
     const q=search.value.trim(),rows=q?query:visible;
     const key=q+'|'+mode+'|'+chosen+'|'+cap+'|'+rows.length+'|'+rows.slice(0,cap).map(e=>e.i).join(',');
     if(key===lastKey)return;
     lastKey=key;
     const header=$('.viewport-title strong');
     header.textContent=(q?t('全库匹配','All matches'):t('视野内震例','In view'))+'  '+fmt(rows.length);
     $('.viewport-title span').textContent=q?t('点选定位','Locate'):t('点选定位  ↗ 详情','Locate · ↗ Open');
     const focused=list.contains(document.activeElement)?document.activeElement.dataset:null;
     const pos=list.scrollTop;
     list.innerHTML=rows.slice(0,cap).map(e=>`<div class="atlas-row ${chosen===e.i?'active':''}"><button type="button" data-pin="${e.i}" aria-pressed="${chosen===e.i}" title="${esc(label(e)+' · '+abbr(e.i))}">
        <small>${esc(e.mt)} <b>${e.m.toFixed(1)}</b></small><span>${esc(label(e))}<time>${e.d.replaceAll('-','.')} · ${abbr(e.i)}</time></span></button>
        <a href="${eventURL(e.i)}" data-open="${e.i}" aria-label="${t('查看震例','Open event')} · ${esc(label(e))}">${ic('upRight',16)}</a></div>`).join('')||
       `<p class="atlas-blank">${q?t('未找到震例，试试年份或 QA 编号。','Try another year or QA identifier.'):t('这里没有匹配的震例。','No matching events here.')}<button data-map="clear">${t('查看全部震例','Show all events')}</button></p>`;
     if(rows.length>cap)list.insertAdjacentHTML('beforeend',`<button class="atlas-more" data-map="more">${t('显示更多','Show more')} · ${fmt(rows.length-cap)}</button>`);
     if(focused?.pin||focused?.open){
       const attr=focused.pin?'pin':'open';
       list.querySelector('[data-'+attr+'="'+focused[attr]+'"]')?.focus({preventScroll:true})
     }
     list.scrollTop=pos;
   }
   function resize(){
     const width=el.clientWidth,height=el.clientHeight;
     if(!width||!height||closed)return;
     const ratio=Math.min(2,window.devicePixelRatio||1);
     if(width===w&&height===h&&canvas.width===Math.round(w*ratio))return;
     w=width;h=height;
     search.placeholder=search.clientWidth<192?t('地名或编号','Place or ID'):inputHint;
     canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio);
     ctx.setTransform(ratio,0,0,ratio,0,0);
     const at=view||initial||{lon:identified.get(chosen)?.lon??144,lat:8,zoom:1};
     view=camera(w,h,at.lon,at.lat,scaleTarget(at.zoom));
     // Resizing clears the backing store. Repaint the terrain and labels in the same frame.
     cancelAnimationFrame(frame);render();
   }
   function scaleTarget(z){return clamp(z,1,clamp(340000/w,200,2048))}
   function move(x,y,z){
     if(!view)return;
     view=camera(w,h,x,y,scaleTarget(z));changed()
   }
   function changed(){
     hint.hidden=true;pointed=null;
     el.classList.add('moving');
     clearTimeout(opacityTimer);
     opacityTimer=setTimeout(()=>el.classList.remove('moving'),100);
     list.scrollTop=0;cap=50;paint();
   }
   function zoom(x,y,z){
     view=zoomAbout(view,w,h,x,y,scaleTarget(z));
     changed();
   }
   function reset(){
     chosen=0;search.value='';query=[];
     move(144,8,1);
   }
   function centre(id,closer=true){
     const e=identified.get(id);if(!e)return;
     chosen=id;
     if(!active.includes(e)){scope.value=mode='all';groups()}
     search.value='';query=[];
     move(e.lon,e.lat,closer?Math.max(view.zoom,Math.max(5,Math.min(w/116,11))):view.zoom)
   }
   function loadTile(id){
     if(tiles.has(id)||pending.has(id)||pending.size>=5)return;
     const tile=new Image();
     pending.add(id);tile.decoding='async';
     const complete=value=>{
       if(closed)return;
       pending.delete(id);tiles.set(id,value);
       while(tiles.size>45)tiles.delete(tiles.keys().next().value);
       paint()
     };
     tile.onload=()=>complete(tile);
     tile.onerror=()=>complete(null);
     tile.src=base('terrain/'+id+'.webp')+version;
   }
   function terrain(){
     const {lon,lat,sx,pixel,geo}=view;
     const left=lon-w/(2*sx),right=lon+w/(2*sx),top=geo(0),bottom=geo(h);
     ctx.fillStyle='#d3d9d5';ctx.fillRect(0,0,w,h);
     function surface(image,west,north,dx,dy){
       const x=Math.round((west-left)*sx),X=Math.round((west+dx-left)*sx);
       const l=Math.max(0,x),t=Math.max(0,Math.round(pixel(north)));
       const r=Math.min(w,X),b=Math.min(h,Math.round(pixel(north-dy)));
       if(l>=r||t>=b)return;
       // Sample the original registered geographic grid in small strips.
       // Compute each edge from the inverse projection, including at high
       // latitudes. Use exactly the same pixel edges in adjoining tiles.
       const xu=image.naturalWidth/(X-x),yv=image.naturalHeight/dy;
       const strip=clamp(Math.floor(Math.sqrt(sx)*6),4,52);
       const source=v=>clamp((north-geo(v))*yv,0,image.naturalHeight);
       let u=source(t);
       for(let y=t;y<b;y+=strip){
         const end=Math.min(b,y+strip),v=source(end);
         if(v>u)ctx.drawImage(image,(l-x)*xu,u,(r-l)*xu,v-u,l,y,r-l,end-y);
         u=v;
       }
     }
     if(relief.image){
       for(let x=Math.floor((left+180)/360)*360-180;x<right;x+=360)surface(relief.image,x,90,360,180)
     }
     let slots=0,ready=0;
     if(sx>=(navigator.connection?.saveData?48:19)){
       const loads=[];
       for(let y=Math.max(0,Math.floor((90-top)/15));y<Math.min(12,Math.ceil((90-bottom)/15));y++){
         for(let x=Math.floor((left+180)/15);x<Math.ceil((right+180)/15);x++){
           const key=((x+24)%24)+'-'+y,west=x*15-180,north=90-y*15,tile=tiles.get(key);
           slots++;
           if(tile){
             tiles.delete(key);tiles.set(key,tile);
             surface(tile,west,north,15,15);ready++;
           }else if(!tiles.has(key))loads.push([key,Math.hypot(west+7.5-lon,north-7.5-lat)]);
         }
       }
       for(const [id] of loads.sort((a,b)=>a[1]-b[1]))loadTile(id)
     }
     const coarse=relief.detailed;
     $('#atlas-detail').textContent=ready&&ready===slots?'1′':
       ready?(coarse?'6′ / 1′':t('局部 1′','Partial 1′')):coarse?'6′':relief.image?t('概览','Overview'):'—';
     const step=[.02,.05,.1,.2,.5,1,2,5,10,15,20,30,45,60,90].find(d=>sx*d>Math.min(117,w/5))||90;
     ctx.save();ctx.beginPath();
     const marks=[];
     for(let i=Math.ceil(left/step);i<=Math.floor(right/step);i++){
       const x=(step*i-left)*sx;
       ctx.moveTo(x,0);ctx.lineTo(x,h);
       if(x>29&&x<w-36)marks.push([wrap(i*step),false,x,13]);
     }
     for(let i=Math.ceil(bottom/step);i<=Math.floor(top/step);i++){
       const y=pixel(step*i);
       ctx.moveTo(0,y);ctx.lineTo(w,y);
       if(y>26&&y<h-44)marks.push([i*step,true,6,y-5]);
     }
     ctx.strokeStyle='rgba(80,73,62,.31)';ctx.lineWidth=.6;ctx.stroke();
     ctx.font='500 10px Manrope, sans-serif';ctx.textBaseline='middle';
     ctx.fillStyle='#4d4941';ctx.strokeStyle='rgba(253,251,243,.95)';ctx.lineWidth=2.5;
     for(const [n,ns,x,y] of marks){
       ctx.textAlign=ns?'left':'center';
       const text=Number(Math.abs(n).toFixed(2))+'°'+(Math.abs(n)<.001||Math.abs(n)===180?'':ns?n<0?'S':'N':n<0?'W':'E');
       ctx.strokeText(text,x,y);ctx.fillText(text,x,y)
     }
     ctx.restore();
     if(showPlates&&plates){
       ctx.save();ctx.beginPath();
       for(const line of plates){
         let prev=null;
         for(const p of line){
           const [x,y]=view.point(...p);
           if(prev){
             const [X,Y]=prev,dx=x-X;
             if(Math.abs(dx)>sx*180){
               const shift=Math.sign(dx)*360*sx;
               ctx.moveTo(X,Y);ctx.lineTo(x-shift,y);ctx.moveTo(X+shift,Y);ctx.lineTo(x,y)
             }else ctx.lineTo(x,y)
           }else ctx.moveTo(x,y);
           prev=[x,y];
         }
       }
       ctx.lineJoin='round';ctx.strokeStyle='rgba(255,252,242,.79)';ctx.lineWidth=2.8;ctx.stroke();
       ctx.strokeStyle='#6f4364';ctx.lineWidth=1.45;ctx.stroke();ctx.restore();
     }
   }
   function readout(x,y){
     const [lon,lat]=view.position(x,y);
     $('.map-coord').textContent=coord(lat,true)+'  '+coord(lon,false);
   }
   function render(){
     frame=0;if(closed||!view)return;
     const {lat,sx,zoom}=view;
     terrain();
     canvas.dataset.zoom=zoom.toFixed(3);
     canvas.dataset.lon=view.lon.toFixed(5);canvas.dataset.lat=lat.toFixed(5);
     const perKm=sx/(111.195*Math.max(.001,Math.cos(lat*Math.PI/180)));
     const scale=$('.map-scale');
     const raw=Math.min(118,w*.28)/perKm,exponent=10**Math.floor(Math.log10(raw));
     const distance=exponent*([5,2,1].find(n=>n*exponent<=raw)||1);
     scale.style.width=distance*perKm+'px';
     scale.textContent=distance>=1?Math.round(distance)+' km':Math.round(distance*1000)+' m';
     if(!pointed)readout(w/2,h/2);
     layer('out').disabled=zoom<=1;
     layer('in').disabled=zoom>=scaleTarget(Infinity)-.001;
     layer('centre').disabled=!chosen;
     candidates=[];
     for(const e of active){
       const [x,y]=view.point(e.lon,e.lat);
       if(x<0||y<0||x>w||y>h)continue;
       const r=clamp((1.48+Math.max(0,e.m-4.5)**2*.42)*(w<520?.72:1)+Math.log2(zoom)*.38,1.45,10);
       candidates.push({e,x,y,r,hot:e.i===chosen})
     }
     candidates.sort((a,b)=>Number(b.hot)-Number(a.hot));
     visible=candidates.map(p=>p.e);
     for(let i=candidates.length-1;i>=0;i--){
       const {e,x,y,r,hot}=candidates[i];
       if(hot){
         ctx.beginPath();ctx.arc(x,y,r+6,0,Math.PI*2);
         ctx.fillStyle='#ff7b364d';ctx.fill();ctx.strokeStyle='#612a18';ctx.lineWidth=1.3;ctx.stroke()
       }
       ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);
       ctx.fillStyle=hot?'#ee4915':e.m>=8?'#772136':e.m>=7?'#bd351c':e.m>=6.5?'#dc6a20db':'#805927b8';
       ctx.fill();ctx.strokeStyle=hot?'#fff':'rgba(255,253,245,.88)';ctx.lineWidth=hot?2:e.m>=7?.9:.58;ctx.stroke()
     }
     const reserved=[{l:w-53,t:0,r:w,b:185},{l:0,t:h-39,r:251,b:h},{l:w-181,t:h-39,r:w,b:h}];
     const labels=spaced(candidates,w,h,ctx,zoom,label,reserved,showNames);
     const retain=new Set();
     for(const {e,x,y,l,t:top,width,height,hot} of labels){
       const toX=clamp(x,l,l+width),toY=clamp(y,top,top+height);
       ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(toX,toY);
       ctx.strokeStyle=hot?'#362a22':'#57463ab3';ctx.lineWidth=.85;ctx.stroke();
       let a=names.querySelector('[data-tag="'+e.i+'"]');
       if(!a){
         a=document.createElement('a');
         a.className='map-label';a.dataset.tag=e.i;a.href=eventURL(e.i);a.draggable=false;
         a.title=label(e)+' · '+e.d+' · '+e.mt+' '+e.m.toFixed(1);
         a.setAttribute('aria-label',a.title);
         a.innerHTML=`<span>${esc(label(e))}</span><b>${e.m.toFixed(1)}</b>`;
         names.append(a);
       }
       a.classList.toggle('picked',hot);
       a.style.cssText=`transform:translate(${l}px,${top}px);width:${width}px;height:${height}px`;
       retain.add(a)
     }
     for(const a of Array.from(names.children))if(!retain.has(a))a.remove();
     updateList()
   }
   function point(evt){
     const rect=canvas.getBoundingClientRect();
     return [evt.clientX-rect.left,evt.clientY-rect.top]
   }
   function closest(x,y,r=12){
     let distance=r,hit=null;
     for(const p of candidates){
       const d=Math.hypot(x-p.x,y-p.y)-p.r*.55;
       if(d<distance){distance=d;hit=p}
     }
     return hit;
   }
   function hover(x,y){
     pointed=[x,y];readout(x,y);
     const at=closest(x,y);
     canvas.style.cursor=at?'pointer':'grab';
     hint.hidden=!at;
     if(!at)return;
     const {e}=at;
     hint.innerHTML=`<b>${esc(label(e))}</b> <span>${esc(e.mt)} ${e.m.toFixed(1)} · ${e.d}</span>`;
     hint.style.left=clamp(x+15,8,w-hint.offsetWidth-10)+'px';
     hint.style.top=(y>hint.offsetHeight+24?y-12-hint.offsetHeight:y+20)+'px';
   }
   function grab(){
     const [[x,y],[u,v]=[x,y]]=[...moves.values()];
     const cx=(x+u)/2,cy=(y+v)/2;
     return {distance:Math.max(1,Math.hypot(u-x,v-y)),x:cx,y:cy};
   }
   function control(name){
     switch(name){
       case 'reset':reset();break;
       case 'in':zoom(w/2,h/2,view.zoom*1.65);break;
       case 'out':zoom(w/2,h/2,view.zoom/1.65);break;
       case 'centre':centre(chosen);break;
       case 'clear':scope.value=mode='all';reset();groups();break;
       case 'more':cap+=50;updateList();break;
       case 'names':showNames=!showNames;mark(layer('names'),showNames);paint();break;
       case 'plates':togglePlates(!showPlates);break;
     }
   }
   async function togglePlates(on){
     showPlates=on;mark(layer('plates'),on);
     layer('plates').innerHTML=ic('fault',15)+t('板块边界','Plates');$('.plate-source').hidden=!on;paint();
     if(!on||plates)return;
     try{
       const response=await fetch(base('terrain/pb2002.gmt')+version,{signal:ctrl.signal});
       if(!response.ok)throw Error('PB2002');
       const lines=boundaries(await response.text());
       if(!lines.length)throw Error('PB2002');
       plates=lines;paint()
     }catch{
       if(closed||!showPlates)return;
       showPlates=false;mark(layer('plates'),false);
       $('.plate-source').hidden=true;
       layer('plates').textContent=t('重新加载边界','Retry plates');
     }
   }
   on(dialog,'click',e=>{
     const node=e.target.closest('[data-map],[data-pin]');if(!node)return;
     if(node.dataset.pin)centre(+node.dataset.pin);
     else control(node.dataset.map)
   });
   on(scope,'change',()=>{mode=scope.value;search.value='';list.scrollTop=0;groups()});
   on(search,'input',()=>{clearTimeout(textTimer);textTimer=setTimeout(find,85)});
   on(search,'keydown',ev=>{
     if(ev.isComposing)return;
     if(ev.key==='Enter'){
       ev.preventDefault();clearTimeout(textTimer);find();
       if(query.length){centre(query[0].i);search.blur()}
     }
     if(ev.key==='Escape'&&search.value){ev.preventDefault();search.value='';find()}
   });
   on(canvas,'keydown',ev=>{
     if(ev.ctrlKey||ev.altKey||ev.metaKey)return;
     const {lon,sx}=view;
     const step={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[ev.key];
     if(step)move(lon+w*.18*step[0]/sx,view.geo(h/2-h*.18*step[1]),view.zoom);
     else if(['+','='].includes(ev.key))control('in');
     else if(ev.key==='-')control('out');
     else if(ev.key==='Home'||ev.key==='0')control('reset');
     else return;
     ev.preventDefault();
   });
   on(el,'wheel',ev=>{
     if(ev.target.closest('.atlas-buttons')||!view)return;
     ev.preventDefault();
     const delta=ev.deltaY*(ev.deltaMode===1?24:ev.deltaMode===2?h:1);
     const factor=clamp(delta*(ev.ctrlKey?.011:.0029),-.68,.68);
     zoom(...point(ev),view.zoom*Math.exp(-factor))
   },{passive:false});
   on(canvas,'dblclick',ev=>{ev.preventDefault();zoom(...point(ev),view.zoom*2)});
   // A label remains an ordinary link for a tap, a modified click and a
   // keyboard activation. A drag or second touch transfers pointer capture
   // to the canvas before the label can be repositioned or culled.
   let onLabel=false;
   function dragging(){
     dragged=true;
     for(const id of moves.keys())if(!canvas.hasPointerCapture(id))canvas.setPointerCapture(id);
   }
   on(el,'pointerdown',ev=>{
     if(ev.button!==0||moves.size>=2||!view)return;
     const target=ev.target.closest('canvas,.map-label');
     if(!target)return;
     if(!moves.size){dragged=false;onLabel=target!==canvas}
     moves.set(ev.pointerId,point(ev));
     if(moves.size===2)dragging();
     else target.setPointerCapture(ev.pointerId);
     hint.hidden=true;
     gesture={...grab(),start:view};canvas.style.cursor='grabbing';
   });
   on(el,'pointermove',ev=>{
     const [x,y]=point(ev);
     if(!moves.has(ev.pointerId)){
       if(ev.target===canvas&&ev.pointerType==='mouse'&&!moves.size)hover(x,y);
       return
     }
     moves.set(ev.pointerId,[x,y]);
     const now=grab(),{start}=gesture;
     const dx=now.x-gesture.x,dy=now.y-gesture.y;
     if(!dragged&&Math.hypot(dx,dy)<(ev.pointerType==='touch'?7:4))return;
     if(!dragged)dragging();
     const z=scaleTarget(start.zoom*now.distance/gesture.distance);
     const v=zoomAbout(start,w,h,gesture.x,gesture.y,z);
     move(v.lon-dx/v.sx,v.geo(h/2-dy),z)
   });
   function release(ev){
     if(!moves.has(ev.pointerId))return;
     if(ev.type==='lostpointercapture'&&ev.target!==canvas&&canvas.hasPointerCapture(ev.pointerId))return;
     const [x,y]=point(ev);
     moves.delete(ev.pointerId);
     if(moves.size){gesture={...grab(),start:view};return}
     canvas.style.cursor='grab';
     if(!dragged&&!onLabel&&ev.type==='pointerup'){
       const hit=closest(x,y,ev.pointerType==='touch'?19:12);
       if(hit)centre(hit.e.i,false);
       else {chosen=0;paint()}
     }
     gesture=null;
   }
   for(const type of ['pointerup','pointercancel','lostpointercapture'])on(el,type,release);
   on(names,'click',ev=>{if(dragged&&ev.detail)ev.preventDefault()}, {capture:true});
   on(canvas,'pointerleave',()=>{pointed=null;hint.hidden=true;readout(w/2,h/2)});
   const observer=new ResizeObserver(resize);
   observer.observe(el);
   if(!relief.detailed)on(relief,'load',paint);
   // Discard only failed requests. Keep the camera, loaded relief and selection.
   on(window,'online',()=>{
     for(const [id,tile] of tiles)if(!tile)tiles.delete(id);
     paint()
   });
   mark(layer('names'),showNames);
   groups();resize();
   if(showPlates)togglePlates(true);
   return {
     state:()=>({lon:view.lon,lat:view.lat,zoom:view.zoom,mode,chosen,names:showNames,plates:showPlates,q:search.value}),
     destroy(){
       closed=true;observer.disconnect();ctrl.abort();cancelAnimationFrame(frame);
       clearTimeout(textTimer);clearTimeout(opacityTimer);tiles.clear();pending.clear()
     }
   }
 }
 window.QuakeMap={open,viewLink,readView}
})();
