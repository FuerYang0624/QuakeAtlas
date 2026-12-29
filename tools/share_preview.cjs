// Optional. Run after building public/catalog.json to export a static link preview.
// Render the real web typography, mark and catalogue projection without a network.
'use strict';
const fs=require('node:fs');
const {join}=require('node:path');
const {chromium}=require('playwright');
const root=join(__dirname,'..');
const asset=name=>fs.readFileSync(join(root,'site',name));
async function render(){
 const browser=await chromium.launch({channel:process.env.QA_CHANNEL||'chrome',headless:true});
 try{
   const page=await browser.newPage({viewport:{width:1200,height:630},deviceScaleFactor:1});
   const {events}=JSON.parse(fs.readFileSync(join(root,'public/catalog.json'),'utf8'));
   await page.setContent(`<!doctype html><html lang="zh-CN"><meta charset="utf-8">
   <style>
    @font-face{font-family:Manrope;src:url(data:font/woff2;base64,${asset('manrope-latin.woff2').toString('base64')});font-weight:200 800}
    *{box-sizing:border-box}
    body{height:100vh;margin:0;background:linear-gradient(118deg,#08193f,#153570);color:#fff;font:600 26px/1.4 Manrope,"PingFang SC","Noto Sans CJK SC",sans-serif}
    canvas,section{position:absolute;inset:0}
    section{padding:68px 74px;background:linear-gradient(90deg,#091941 0%,#0a1b43df 32%,#0b1c4400 57%)}
    header{font:800 39px/1 Manrope;letter-spacing:-.045em;display:flex;gap:15px;align-items:center}
    header svg{background:white;border-radius:50%;width:59px;height:59px;padding:6px}
    h1{margin:56px 0 26px;font-size:80px;line-height:1.23;letter-spacing:.02em;font-weight:710}
    p{margin:0;color:#d8e4ff;font-size:25px;letter-spacing:.03em}
    i{display:inline-block;background:#5574ae;height:21px;width:2px;vertical-align:-2px;margin:0 18px}
    footer{display:flex;gap:15px;align-items:center;margin-top:53px;font-size:17px;color:#b5cfff;letter-spacing:.07em}
    footer svg{color:#ff8b69}
   </style>
   <canvas width="1200" height="630"></canvas>
   <section><header>${asset('mark.svg')}QuakeAtlas</header>
   <h1>地震与海啸<br>文献库</h1><p>震例追踪<i></i>期刊检索<i></i>双语导读</p>
   <footer><svg width="42" height="32" viewBox="0 0 42 32" fill="none" stroke="currentColor" stroke-width="3" stroke-linejoin="round"><path d="M0 16H9L13 9L19 28L25 3L30 20L34 16H42"/></svg>EARTHQUAKE &amp; TSUNAMI RESEARCH</footer>
   </section></html>`);
   await page.addScriptTag({path:join(root,'site/globe.js')});
   await page.evaluate(async ({events,image})=>{
     const tex=new Image();tex.src=image;
     await Promise.all([document.fonts.ready,tex.decode()]);
     const ctx=document.querySelector('canvas').getContext('2d');
     const {spot}=window.QuakeGlobe.draw(ctx,1200,630,events,events.find(e=>e.i===277),tex);
     for(const [r,color] of [[16,'#ff7b4180'],[10,'#fff'],[6,'#ff643d']]){
       ctx.beginPath();ctx.arc(...spot,r,0,Math.PI*2);ctx.fillStyle=color;ctx.fill()
     }
   },{events:events.filter(e=>e.m>=6.5),image:'data:image/webp;base64,'+asset('relief.webp').toString('base64')});
   await page.screenshot({path:process.argv[2]||join(root,'site/share.png')});
 }finally{await browser.close()}
}
render().catch(err=>{console.error(err);process.exitCode=1});
