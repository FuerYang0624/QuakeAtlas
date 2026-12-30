'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const I=require('../site/records.js'),O=require('../site/observations.js');
test('Keep multiple file windows but validate directory, origin and station',()=>{
 const ref={directory:'20250729_kamchatka',count:1,date:'2025-07-29',earthquake:5};
 const r=['dart21413_20250727to20250803_meter.txt','21413','2025-07-27T00:00:00Z','2025-08-03T00:00:00Z',20,1,2];
 const a=I.seriesRows(event,ref,[r]);
 assert.equal(I.seriesTable(event,a)[1].at(-1),'https://www.ngdc.noaa.gov/hazard/data/DART/20250729_kamchatka/dart21413_20250727to20250803_meter.txt');
 assert.equal(I.reportURL('../../OtherSite'),'');
 assert.throws(()=>I.seriesRows(event,{...ref,earthquake:4},[r]));
 assert.throws(()=>I.seriesRows(event,{...ref,directory:'../other'},[r]));
 assert.throws(()=>I.seriesRows(event,ref,[['../'+r[0],...r.slice(1)]]));
 assert.throws(()=>I.seriesRows(event,ref,[[r[0],'33333',...r.slice(2)]]));
 assert.throws(()=>I.seriesRows(event,{...ref,count:2},[r,r]));
});
const event={id:3145,t:'2025-07-29T23:24:52Z',lat:0,lon:179.8,wave:{id:6044,valid:4},ncei:5};
test('Use the UTC origin day, inclusive time windows and dateline-aware distance',()=>{
 const span=['2025-07-29','2025-08-01',2],late=['2025-07-30','2025-08-01',2];
 const rows=I.collectStations(event,[['ABC1',0,-179.9,span,late,null],['ABC2',0,179.7,null,span,span],
  ['ABC3',0,179.8,late,late,null],['ABC4',0,1,span,null,null]],O.distance);
 assert.deepEqual(rows.map(v=>v.name),['ABC2','ABC1']);
 assert.equal(rows[1].available[1],null);
 assert.ok(rows[1].km<34&&rows[1].km>33);
 assert.equal(I.table(event,rows,false).length,4);
 assert.ok(I.stationURL('ABC2',2).endsWith('rapids_5min/kenv/ABC2/'));
 assert.throws(()=>I.stationURL('../!'));
});
test('Water heights preserve type, explicit zero, blanks, IDs and source link',()=>{
 const r=['2025-07-29',6044,5,345,4,1,3,11.11,-53.3,0,null,236.14,0,'D46412 BPR','PACIFIC','USA'];
 assert.equal(I.waterRows(event,[r])[0][3],345);
 assert.ok(I.gauges(r).dart.endsWith('deployments/46412/'));
 assert.ok(I.gauges(r).source.endsWith('/runups/345'));
 const row=I.table(event,[r],true)[1];assert.equal(row[10],0);assert.equal(row[11],null);
 for(const i of [0,1,2,3,4,6])assert.throws(()=>I.waterRows(event,[r.map((v,j)=>i===j?null:v)]));
 assert.ok(I.csv([[null,0,-12,'=1+3',' +cmd','P"ier']]).includes(",0,-12,\"'=1+3\",\"' +cmd\",\"P\"\"ier\""));
});
