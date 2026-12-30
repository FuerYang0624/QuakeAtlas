"use strict";
// Orthographic projection of the site's SRTM15+ shaded relief. The texture,
// graticule, selected location and catalogue dots all use the same rotation.
window.QuakeGlobe = (() => {
 const deg = Math.PI / 180, tau = Math.PI * 2;
 // A streaming WebP can already have dimensions while drawImage still
 // returns transparent pixels. Publish only decoded layers, in increasing
 // resolution order. All views share the same images and readiness events.
 function loadRelief(previewURL, detailURL) {
   const layer = new EventTarget();
   const preview = new Image(), detail = new Image();
   layer.image = null;
   layer.detailed = false;
   function ready({target}) {
     if (layer.detailed || !target.complete || !target.naturalWidth) return;
     layer.image = target;
     layer.detailed = target === detail;
     layer.dispatchEvent(new Event('load'));
   }
   preview.addEventListener('load', ready);
   detail.addEventListener('load', ready);
   layer.recover = () => {
     if (layer.detailed) return;
     if (preview.complete && !preview.naturalWidth) preview.src = previewURL;
     if (detail.complete && !detail.naturalWidth) detail.src = detailURL;
   };
   preview.src = previewURL;
   detail.src = detailURL;
   return layer;
 }
 let texture = null;
 function terrain(layer) {
   const relief = layer.image;
   if (!relief || texture?.image === relief) return texture;
   const canvas = document.createElement('canvas');
   const w = canvas.width = relief.naturalWidth, h = canvas.height = relief.naturalHeight;
   const c = canvas.getContext('2d',{willReadFrequently:true});
   c.drawImage(relief,0,0);
   const frame = c.getImageData(0,0,w,h), pixels = frame.data;
   // The GMT texture is already shaded and colourized by tools/terrain.py.
   texture = {image:relief,canvas,pixels,w,h};
   return texture;
 }
 let buffer,frame,source,quakes;
 // A flight interpolates the actual centre of the same orthographic projection,
 // following the short direction through 180°. No translated screenshots.
 function flight(from, to, paint, finished) {
   const degrees=(to.lon-from.lon+540)%360-180,delta=to.lat-from.lat;
   const duration=345+Math.min(305, Math.hypot(degrees,delta)*2.3);
   let start,frame;
   function step(timestamp) {
     start??=timestamp;
     const f=Math.min(1,(timestamp-start)/duration);
     if(f===1){finished();return}
     const k=f*f*(3-2*f);
     paint({lon:from.lon+k*degrees,lat:from.lat+k*delta});
     frame=requestAnimationFrame(step);
   }
   frame=requestAnimationFrame(step);
   return ()=>cancelAnimationFrame(frame);
 }
 function draw(ctx,w,h,events,anchor,relief,moving=false) {
   const mobile=w<=780, small=w<600;
   const radius=mobile?Math.max(228,w*.44):Math.min(545,Math.max(322,w*.323));
   // On narrow screens leave the epicentre beside the title, above the
   // full-width metrics and search field, even as the headline wraps.
   const cx=small?w*.96:mobile?w*.942:w*.5+Math.min(w*.242,355);
   const cy=small?Math.min(h*.48,88+radius*.22):h*.575;
   const lon0=(anchor.lon+(mobile?9:11))*deg;
   const lat0=Math.max(-85,Math.min(85,anchor.lat-(mobile?13:6.5)))*deg;
   const co=Math.cos(lat0), si=Math.sin(lat0);
   function project(lon,lat) {
     const dl=lon*deg-lon0, p=lat*deg, a=Math.cos(p), b=Math.sin(p), k=a*Math.cos(dl);
     if(k*co+b*si<=0)return;
     return [cx+radius*a*Math.sin(dl), cy-radius*(co*b-si*k)];
   }
   const spot=!moving&&project(anchor.lon,anchor.lat);
   // Fine limb and meridian guide, printed outside the projected disk.
   for(const offset of [10,17]){
     ctx.beginPath();ctx.arc(cx,cy,radius+offset,0,tau);
     ctx.strokeStyle=offset===10?'rgba(89,77,64,.22)':'rgba(89,77,64,.10)';
     ctx.lineWidth=.75;ctx.stroke()
   }
   ctx.save();
   ctx.beginPath();ctx.arc(cx,cy,radius,0,tau);ctx.clip();
   ctx.fillStyle='#d5d5cd';ctx.fillRect(0,0,w,h);
   const tex=terrain(relief);
   if(tex) {
     // Sample only the visible portion. Going beyond the grid resolution on
     // high-DPI devices does not reveal additional topography.
     const x0=Math.max(0,Math.floor(cx-radius)), x1=Math.min(w,Math.ceil(cx+radius));
     const scale=moving?Math.min(.8,Math.sqrt(145000/(h*(x1-x0)))):Math.min(1.35,ctx.canvas.width/w);
     const sw=Math.ceil((x1-x0)*scale),sh=Math.ceil(h*scale);
     const layer=buffer ||= document.createElement('canvas');
     if(layer.width!==sw || layer.height!==sh || !frame) {
       layer.width=sw;layer.height=sh;
       frame=layer.getContext('2d').createImageData(sw,sh);
     }else frame.data.fill(0);
     const c=layer.getContext('2d'),dst=frame.data;
     const {w:tw,h:th,pixels}=tex;
     for(let j=0;j<sh;j++){
       const v=(cy-(j+.5)*h/sh)/radius, r2=1-v*v;
       for(let i=0;i<sw;i++){
         const u=(x0+(i+.5)*(x1-x0)/sw-cx)/radius;
         if(u*u>=r2)continue;
         const z=Math.sqrt(r2-u*u);
         const lng=lon0+Math.atan2(u,z*co-v*si);
         const lat=Math.asin(v*co+z*si);
         const x=(Math.floor((lng/tau+.5)*tw)%tw+tw)%tw;
         const y=Math.min(th-1,Math.floor((.5-lat/Math.PI)*th));
         const from=(y*tw+x)*4, to=(j*sw+i)*4;
         const light=.80+.21*z-.055*u+.08*v;
         const fog=1-z;
         const haze=fog*fog*fog*fog*fog;
         dst[to]=pixels[from]*light+48*haze;
         dst[to+1]=pixels[from+1]*light+44*haze;
         dst[to+2]=pixels[from+2]*light+39*haze;
         dst[to+3]=255;
       }
     }
     c.putImageData(frame,0,0);
     ctx.drawImage(layer,x0,0,x1-x0,h);
   }
   ctx.beginPath();
   function curve(start,end,at){
     let pen=false;
     for(let v=start;v<=end;v+=moving?3:1){
       const pos=at(v);
       if(pos){if(pen)ctx.lineTo(...pos);else ctx.moveTo(...pos)}
       pen=!!pos;
     }
   }
   for(let lng=-180;lng<180;lng+=15)curve(-90,90,lat=>project(lng,lat));
   for(let lat=-75;lat<90;lat+=15)curve(-180,180,lng=>project(lng,lat));
   ctx.strokeStyle='rgba(73,64,52,.30)';ctx.lineWidth=.65;ctx.stroke();
   const points=[];
   if(source!==events){
     source=events;
     quakes=events.filter(e=>e.m>=6.5).sort((a,b)=>a.m-b.m);
   }
   for(const e of quakes){
     if(e.i===anchor.i)continue;
     const xy=project(e.lon,e.lat);if(!xy)continue;
     const [x,y]=xy;
     if(x<0||x>w||y<0||y>h)continue;
     const r=(1.6+Math.pow(e.m-6.5,1.4)*1.68)*(small?.8:1);
     const large=e.m>=7.5;
     ctx.beginPath();ctx.arc(x,y,r,0,tau);
     ctx.fillStyle=large?'#ae3017':e.m>=7?'#db491b':'rgba(192,76,27,.79)';
     ctx.fill();
     if(large){
       ctx.lineWidth=1;ctx.strokeStyle='#ac3818';ctx.beginPath();ctx.arc(x,y,r+2,0,tau);ctx.stroke();
     }
     if(!moving)points.push([x,y,r,e]);
   }
   if(spot){
     const glow=ctx.createRadialGradient(...spot,0,...spot,88);
     glow.addColorStop(0,'rgba(247,94,24,.23)');glow.addColorStop(1,'rgba(255,99,60,0)');
     ctx.fillStyle=glow;ctx.fillRect(spot[0]-90,spot[1]-90,180,180);
     for(const [r,a] of [[25,.85],[43,.50],[68,.30],[101,.17]]){
       ctx.lineWidth=1;ctx.strokeStyle='rgba(156,62,23,'+a+')';
       ctx.beginPath();ctx.arc(...spot,r*(mobile?.64:1),0,tau);ctx.stroke();
     }
   }
   ctx.restore();
   ctx.beginPath();ctx.arc(cx,cy,radius,0,tau);ctx.lineWidth=1.3;ctx.strokeStyle='rgba(99,90,78,.4)';ctx.stroke();
   return {spot, points};
 }
 return {draw,terrain,flight,loadRelief}
})();
