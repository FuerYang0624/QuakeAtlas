"use strict";
// Orthographic projection of the site's SRTM15+ shaded relief. The texture,
// graticule, selected location and catalogue dots all use the same rotation.
window.QuakeGlobe = (() => {
 const deg = Math.PI / 180, tau = Math.PI * 2;
 let texture = null;
 function terrain(relief) {
   if (!relief.naturalWidth || texture) return texture;
   const canvas = document.createElement('canvas');
   const w = canvas.width = relief.naturalWidth, h = canvas.height = relief.naturalHeight;
   const c = canvas.getContext('2d',{willReadFrequently:true});
   c.drawImage(relief,0,0);
   const frame = c.getImageData(0,0,w,h), pixels = frame.data;
   for (let i = 0; i < pixels.length; i += 4) {
     const r=pixels[i], g=pixels[i+1], b=pixels[i+2];
     const land = Math.max(0,Math.min(1,(r-.48*g+3)*.085));
     pixels[i]   = 2 + r * (.69 + land*.37);
     pixels[i+1] = 5 + g * (.85 + land*.18);
     pixels[i+2] = 10 + b * (1.56 + land*.08);
   }
   c.putImageData(frame,0,0);
   texture = {canvas,pixels,w,h};
   return texture;
 }
 function draw(ctx,w,h,events,anchor,relief) {
   const mobile=w<=780, small=w<600;
   const radius=mobile?Math.max(228,w*.44):Math.min(545,Math.max(322,w*.323));
   const cx=mobile?w*.942:w*.5+Math.min(w*.242,355);
   const cy=h*(small?.61:.575);
   const lon0=(anchor.lon+(mobile?9:11))*deg;
   const lat0=Math.max(-85,Math.min(85,anchor.lat-(mobile?13:6.5)))*deg;
   const co=Math.cos(lat0), si=Math.sin(lat0);
   function project(lon,lat) {
     const dl=lon*deg-lon0, p=lat*deg, a=Math.cos(p), b=Math.sin(p), k=a*Math.cos(dl);
     if(k*co+b*si<=0)return;
     return [cx+radius*a*Math.sin(dl), cy-radius*(co*b-si*k)];
   }
   const spot=project(anchor.lon,anchor.lat);
   const halo=ctx.createRadialGradient(cx,cy,radius*.97,cx,cy,radius*1.24);
   halo.addColorStop(0,'rgba(70,148,255,.44)');halo.addColorStop(.23,'rgba(38,100,224,.18)');halo.addColorStop(1,'rgba(16,74,181,0)');
   ctx.fillStyle=halo;ctx.fillRect(0,0,w,h);
   ctx.save();
   ctx.beginPath();ctx.arc(cx,cy,radius,0,tau);ctx.clip();
   ctx.fillStyle='#133977';ctx.fillRect(0,0,w,h);
   const tex=terrain(relief);
   if(tex) {
     // Sample only the visible portion. Going beyond the grid resolution on
     // high-DPI devices does not reveal additional topography.
     const x0=Math.max(0,Math.floor(cx-radius)), x1=Math.min(w,Math.ceil(cx+radius));
     const scale=Math.min(1.35,ctx.canvas.width/w);
     const layer=document.createElement('canvas');
     const sw=layer.width=Math.ceil((x1-x0)*scale), sh=layer.height=Math.ceil(h*scale);
     const c=layer.getContext('2d'), frame=c.createImageData(sw,sh), dst=frame.data;
     const {w:tw,h:th,pixels}=tex;
     for(let j=0;j<sh;j++){
       const v=(cy-(j+.5)*h/sh)/radius, r2=1-v*v;
       for(let i=0;i<sw;i++){
         const u=(x0+(i+.5)*(x1-x0)/sw-cx)/radius;
         if(u*u>=r2)continue;
         const z=Math.sqrt(r2-u*u);
         const lng=lon0+Math.atan2(u,z*co-v*si);
         const lat=Math.asin(v*co+z*si);
         const x=Math.floor((lng/tau+1.5)*tw)%tw;
         const y=Math.min(th-1,Math.floor((.5-lat/Math.PI)*th));
         const from=(y*tw+x)*4, to=(j*sw+i)*4;
         const light=.85+.21*z-.14*u+.20*v;
         const haze=(1-z)**4;
         dst[to]=pixels[from]*light+58*haze;
         dst[to+1]=pixels[from+1]*light+107*haze;
         dst[to+2]=pixels[from+2]*light+157*haze;
         dst[to+3]=255;
       }
     }
     c.putImageData(frame,0,0);
     ctx.drawImage(layer,x0,0,x1-x0,h);
   }
   ctx.beginPath();
   function curve(start,end,at){
     let pen=false;
     for(let v=start;v<=end;v++){
       const pos=at(v);
       if(pos){if(pen)ctx.lineTo(...pos);else ctx.moveTo(...pos)}
       pen=!!pos;
     }
   }
   for(let lng=-180;lng<180;lng+=15)curve(-90,90,lat=>project(lng,lat));
   for(let lat=-75;lat<90;lat+=15)curve(-180,180,lng=>project(lng,lat));
   ctx.strokeStyle='rgba(182,213,255,.24)';ctx.lineWidth=.65;ctx.stroke();
   const points=[];
   for(const e of events.filter(e=>e.m>=6.5&&e.i!==anchor.i).sort((a,b)=>a.m-b.m)){
     const xy=project(e.lon,e.lat);if(!xy)continue;
     const [x,y]=xy;
     if(x<0||x>w||y<0||y>h)continue;
     const r=(1.34+Math.pow(e.m-6.5,1.4)*1.65)*(small?.8:1);
     const large=e.m>=7.5;
     ctx.beginPath();ctx.arc(x,y,r,0,tau);
     ctx.fillStyle=large?'#ff8462':e.m>=7?'#ffae77':'rgba(255,209,143,.83)';
     ctx.fill();
     if(large){
       ctx.lineWidth=.85;ctx.strokeStyle='#ffc699';ctx.beginPath();ctx.arc(x,y,r+2,0,tau);ctx.stroke();
     }
     points.push([x,y,r,e]);
   }
   if(spot){
     const glow=ctx.createRadialGradient(...spot,0,...spot,88);
     glow.addColorStop(0,'rgba(255,111,55,.26)');glow.addColorStop(1,'rgba(255,99,60,0)');
     ctx.fillStyle=glow;ctx.fillRect(spot[0]-90,spot[1]-90,180,180);
     for(const [r,a] of [[25,.85],[43,.50],[68,.30],[101,.17]]){
       ctx.lineWidth=1;ctx.strokeStyle='rgba(255,195,150,'+a+')';
       ctx.beginPath();ctx.arc(...spot,r*(mobile?.64:1),0,tau);ctx.stroke();
     }
   }
   ctx.restore();
   ctx.beginPath();ctx.arc(cx,cy,radius,0,tau);ctx.lineWidth=1.3;ctx.strokeStyle='rgba(160,210,255,.58)';ctx.stroke();
   return {spot, points};
 }
 return {draw,terrain}
})();
