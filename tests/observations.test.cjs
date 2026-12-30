'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const O=require('../site/observations.js');
const event={t:'2023-02-06T01:17:35Z',lat:37.206,lon:37.028};
test('Use UTC windows and longitude first WKT, including the day boundary',()=>{
 const e={...event,t:'2023-01-01T00:00:23Z'};
 const h=new URL(O.stationURL(e));
 assert.equal(h.hostname,'service.earthscope.org');
 assert.equal(h.searchParams.get('starttime'),'2022-12-31T23:59:23');
 assert.equal(h.searchParams.get('endtime'),'2023-01-01T00:30:23');
 const u=new URL(O.geoURL(e));
 assert.equal(u.hostname,'catalogue.dataspace.copernicus.eu');
 assert.ok(u.searchParams.get('$filter').includes('POINT(37.028 37.206)'));
 assert.equal(new URL(O.bibliography(e)).searchParams.get('etime'),'00:00:59');
 assert.equal(new URL(O.tensor(e)).searchParams.get('list'),'4');
 assert.throws(()=>O.geoURL({...e,lat:'not a coordinate'}));
});
test('Channel window rejects retired epochs, unsafe codes and wrong components',()=>{
 const hd='#Network | Station | Location | Channel | Latitude | Longitude |';
 const row='KO|GAZ||HHZ|37.1|37.0|0|0|0|-90|sensor|1|1|M/S|100|2008-01-01T00:00:00.0000|';
 const list=O.channels(event,[hd,row,row,row.replace('GAZ','BAD')+'2018-12-01T01:00:00.0000',row.replace('GAZ','<X>'),row.replace('HHZ','HHN')].join('\n'));
 assert.equal(list.length,1);
 assert.equal(list[0].key,'KO.GAZ.--.HHZ');
 const u=new URL(list[0].href);
 assert.equal(u.origin,'https://service.earthscope.org');
 assert.equal(u.searchParams.get('location'),'--');
 assert.equal(u.searchParams.get('channel'),'HHZ');
 assert.throws(()=>O.channels(event,'<html>denied</html>'));
});
test('Radar products split by track and compare nearest scenes on each side of the origin',()=>{
 const s=(d,n=14,dir='ASCENDING')=>({
  Name:'S1A_IW_SLC__1SDV_20230204T221732_20230204T221812_015675_01E23A_A888.SAFE',
  Id:'aa012345-6789-1234-abcd-1234567890af',
  ContentDate:{Start:d+'T00:00:00Z',End:d+'T00:01:00Z'},
  Attributes:Object.entries({relativeOrbitNumber:n,orbitDirection:dir,operationalMode:'IW'}).map(([Name,Value])=>({Name,Value}))
 });
 const list=O.scenes(event,{value:[s('2023-01-14'),s('2023-02-03'),s('2023-02-15'),s('2023-02-04',21),
   s('2023-02-07',14,'DESCENDING'),s('2022-11-11'),{...s('2023-02-01'),Id:'invalid'}]});
 assert.equal(list.length,3);
 assert.equal(list[0].before[0].date,'2023-02-03');
 assert.equal(list[0].after.length,1);
 assert.ok(list[0].after[0].href.startsWith('https://catalogue.dataspace.copernicus.eu/odata/v1/Products('));
});
test('Exact station identifiers and source URLs resolve to one event',()=>{
 const main={i:2609,z:'土耳其',e:'Turkey',g:{},alt:[7.8],ids:['202302060117A','625613033','gfz2023cnwr']};
 const search=require('../site/search.js').create([main],{topics:[],terms:[]});
 for(const key of ['gfz2023cnwr','GEOFON gfz2023cnwr','ISC:625613033','Global CMT 202302060117A','https://geofon.gfz.de/eqinfo/event.php?id=gfz2023cnwr#mt']){
   assert.ok(search(key).event(main),key)
 }
});
