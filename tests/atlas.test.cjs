'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {join}=require('node:path');
const D=require('../site/discovery.js');
const M=require('../site/atlas-map.js');
test('paired topics use each event’s own denominator and one unordered shared count',()=>{
 const {series}=require('../site/comparison.js');
 const index={topics:{2:{bp:8,other:10},1:{bp:20,tsunami:34,other:90}},shared:{'1-2':6}};
 const topics={bp:'BP',tsunami:'Tsunami',other:'Other'};
 const full=series(index,[{i:2},{i:1}],topics,[10,100]);
 assert.equal(full.shared,6);
 assert.deepEqual(full.rows.map(r=>r.key),['bp','tsunami','other']);
 assert.deepEqual(full.rows[0].shares,[.8,.2]);
 const empty=series(index,[{i:1},{i:3}],topics,[100,0]);
 assert.equal(empty.shared,0);
 assert(empty.rows.every(r=>r.shares[1]===0));
 assert.equal(series(index,[{i:3},{i:4}],topics,[0,0]).rows.length,0);
});
test('research focus uses publication day, not a proxy for public interest',()=>{
 const stamp='2026-05-01T16:04:12Z',today=Date.parse('2026-05-02')/86400000;
 const event=(i,m,days,s,d='2025-06-01')=>({i,m,d,s,pubDays:days.map(n=>today-n)});
 const events=[event(1,8.8,[0,89,30,29,90,-1]),event(2,7.1,[0,25,64],'one'),event(3,7.3,[0,25,64],'one'),
   event(4,6.5,[0,10,29]),event(5,8.1,[90,119]),event(6,8,[0],'','2024-05-01'),event(7,6.4,[3,4,10]),
   event(8,7,[2],'','2024-05-02'),event(9,7,[0],'','2026-05-03'),{i:10,m:9,d:'2025-12-12',k:{article:400}}];
 assert.equal(D.recentCount(events[0],stamp),4);
 assert.equal(D.recentCount(events[0],stamp,30),2);
 assert.deepEqual(D.researchFocus(events,stamp).map(e=>e.i),[1,4,3,8]);
 assert.deepEqual(D.researchFocus(events,stamp,7,2).map(e=>e.i),[1,3]);
 assert.deepEqual(D.researchFocus(events,'invalid'),[]);
});
test('USGS feed handles corrections and rejects wrong days, type, magnitudes and coordinates',()=>{
 const now=Date.parse('2026-09-03T06:00Z');
 const make=(id,props={},coordinates=[170,-18,30])=>({id,properties:{type:'earthquake',mag:7,time:now-1000,updated:now-10,...props},geometry:{type:'Point',coordinates}});
 const data={type:'FeatureCollection',metadata:{generated:now,status:200},features:[
   make('abc'),make('abc',{mag:6.6,updated:now}),make('old',{time:now-86400001}),make('def',{type:'quarry blast'}),
   make('xyz',{mag:4.4}),make('bad',{},[181,42,7]),make('retired',{status:'deleted'}),make('near',{time:now-500}),
   make('broken!',{mag:8}),make('new',{time:now+1}),make('nan',{mag:null}),null]};
 assert.deepEqual(D.bulletin(data,now).events.map(e=>[e.id,e.m]),[['near',7],['abc',6.6]]);
 data.features.push(make('lastweek',{time:now-9*86400000}),make('expired',{time:now-30*86400000}));
 assert.deepEqual(D.bulletin(data,now,7).events.map(e=>e.id),['near','abc','old']);
 assert.deepEqual(D.bulletin(data,now,30).events.map(e=>e.id),['near','abc','old','lastweek']);
 assert.throws(()=>D.bulletin(data,now,100));
 assert.throws(()=>D.bulletin({},now));
});
test('a shared map encodes only the public camera, event and layers',()=>{
 const current={lon:-67.901234,lat:10.595,zoom:50.000012,mode:'70',plates:true,names:false,chosen:3310,q:'unpublished draft'};
 const link=M.viewLink(current);
 assert.equal(link,'?map=-67.90123,10.595,50&locate=3310&layer=70&plates=1&labels=0');
 const decode=s=>M.readView(new URLSearchParams(s));
 assert.deepEqual(decode(link),{lon:-67.90123,lat:10.595,zoom:50,mode:'70',plates:true,names:false});
 assert.equal(M.viewLink({...current,mode:'list',plates:false,names:true,chosen:0}),'?map=-67.90123,10.595,50');
 assert.equal(decode('?map=179,17,1&layer=list').mode,'all');
 for(const bad of ['','0,0','90,60,0','0,-86,2','200,30,1','0,0,1e7','0,0,Infinity','0,0,3000','0,0,2,3','a,1,2']){
   assert.equal(decode('?map='+bad),null,bad)
 }
});
test('zoom and drag preserve coordinates through the date line and across hemispheres',()=>{
 const size=[1080,742];
 for(const [lon,lat] of [[179.99,48],[-179.95,-23],[28,73],[102,0],[-65,10]]){
   const v=M.camera(...size,lon,lat,7);
   for(const [x,y] of [[20,360],[725,200],[1070,490],[540,371]]){
     const before=v.position(x,y),after=M.zoomAbout(v,...size,x,y,17).position(x,y);
     assert(Math.abs(M.wrap(before[0]-after[0]))<1e-7);
     assert(Math.abs(before[1]-after[1])<1e-7);
     const hit=v.point(...before);
     assert(Math.hypot(x-hit[0],y-hit[1])<1e-6)
   }
 }
 const seam=M.camera(1080,742,179,0,3);
 assert(Math.abs(seam.point(-179,0)[0]-558)<1e-6);
});
test('PB2002 segments keep their original breaks and valid coordinates',()=>{
 const lines=M.boundaries(readFileSync(join(__dirname,'../site/terrain/pb2002.gmt'),'utf8'));
 assert(lines.length>200&&lines.flat().length>5500);
 assert(lines.every(line=>line.length>1&&line.every(([x,y])=>Math.abs(x)<=180&&Math.abs(y)<=90)));
});
test('mobile map places a selected label clear of a second mainshock even when names are long',()=>{
 for(const [w,h,measured] of [[390,344,76],[294,232,150],[320,275,150]]){
   const v=M.camera(w,h,-67.9,10.52,50);
   const points=[[3310,-67.221,10.595,7.5],[3309,-68.556,10.371,7.2]].map(([i,lon,lat,m])=>{
     const [x,y]=v.point(lon,lat);
     return {e:{i,m,k:{}},hot:i===3310,x,y,r:6};
   });
   const render=names=>M.spaced(points,w,h,{measureText:()=>({width:measured})},50,e=>String(e.i),
     [{l:w-53,t:0,r:w,b:185},{l:0,t:h-39,r:251,b:h},{l:w-181,t:h-39,r:w,b:h}],names);
   for(const names of [true,false]){
     const tags=render(names);
     assert.equal(tags[0]?.e.i,3310);
     if(names&&w>=320)assert.equal(tags.length,2);
     if(!names)assert.equal(tags.length,1);
     for(const tag of tags)for(const {x,y,r} of points){
       assert(x+r<tag.l||x-r>tag.l+tag.width||y+r<tag.t||y-r>tag.t+tag.height);
     }
   }
 }
});
test('selected label takes precedence at high density without hiding unrelated controls',()=>{
 const e=i=>({i,m:7.8,k:{},z:'Japan'});
 const points=Array.from({length:200},(_,i)=>({e:e(i),hot:i===0,x:60+i%31*12,y:44+i%17*13,r:5}));
 const labels=M.spaced(points,480,300,{measureText:()=>({width:45})},13,v=>v.z,[{l:330,t:0,r:480,b:60}]);
 assert.equal(labels[0].e.i,0);assert(labels.length>1);
 for(const [i,a]of labels.entries()){
   for(const b of labels.slice(i+1))assert(a.l+a.width<=b.l||b.l+b.width<=a.l||a.t+a.height<=b.t||b.t+b.height<=a.t);
   assert(a.l+a.width<=330||a.t>=60)
 }
});
