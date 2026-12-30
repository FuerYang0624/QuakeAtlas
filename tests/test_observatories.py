"""Independent directories, time bounds, ambiguous records and retries."""
import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import observatories as o
from catalogue import Pool
from update import Probe

head='Sta Lat(deg) Long(deg) Hgt(m) X(m) Y(m) Z(m) Dtbeg Dtend Dtmod NumSol StaOrigName'
site='AB_2 12.3456 231.1223 0 0 0 0 2010-09-01 2010-09-03 2010-09-09 2'
def runup(index=5):
    return dict(year=2013,month=9,day=24,tsunamiEventId=5506,earthquakeEventId=10039,
                id=index,doubtful='n',publish=True,sourceCauseCode=3,sourceEventValidity=4,
                locationName='  Example   Pier ',typeMeasurementId=2,runupHt=0)
def event():
    v=dict(t='2013-09-24T11:29:47Z',lat=26.951,lon=65.5009,m=7.7,id='usb000jyiv',type='mww',z=15,place='Pakistan')
    return dict(solutions={'usgs':v},t=v['t'],ncei=10039,wave={'id':5506,'valid':4})
class Inventory(unittest.TestCase):
    def test_gnss_wrap_and_validation(self):
        s=o.holdings(head+'\n'+site)
        self.assertEqual(s['AB_2'],[12.3456,-128.8777,'2010-09-01','2010-09-03',2])
        self.assertEqual(o.positions(s,{},s)[0][3:],[s['AB_2'][2:],None,s['AB_2'][2:]])
        with self.assertRaises(ValueError):o.positions(s,{'AB_2':[20,-110]},s)
        for malformed in [site+'\n'+site,site.replace('AB_2','A.31'),site.replace('231.1223','nan'),
                          site[:-1]+'8',site.replace('09-01','09-12')]:
            with self.assertRaises(ValueError):o.holdings(head+'\n'+malformed)
        with self.assertRaises(ValueError):o.holdings(head+'\n'+site,minimum=30)
    def test_only_public_valid_observations(self):
        r=runup()
        row=o.observation(r)
        self.assertEqual(row[9:11],[0,None])
        self.assertEqual(row[13],'Example Pier')
        for edit in [dict(publish=False),dict(doubtful='y'),dict(doubtful='m'),dict(doubtful='a'),
                     dict(earthquakeEventId=None),dict(sourceCauseCode=6),dict(sourceEventValidity=1)]:
            self.assertIsNone(o.observation(dict(r,**edit)))
        for edit in [dict(runupHt='1'),dict(latitude=92),dict(travHours=2,travMins=60),dict(typeMeasurementId=99)]:
            with self.assertRaises(ValueError):o.observation(dict(r,**edit))
        self.assertIsNone(o.observation(dict(r,travMins=22))[12])
        self.assertEqual(o.observation(dict(r,travHours=0,travMins=22))[12],22)
    def test_page_and_year_guards(self):
        def page(n):
            return dict(items=[runup(i)for i in range(1,201)]if n==1 else [runup(201)],
                        totalItems=201,itemsPerPage=200,totalPages=2,page=n)
        out,size=o.validate_pages(page,2013,2013)
        self.assertEqual((len(out),size),(201,201))
        for change in [dict(totalItems=202),dict(items=[]),dict(items=[runup(1)]),
                       dict(page=1),dict(items=[dict(runup(201),year=2012)])]:
            with self.assertRaises(ValueError):o.validate_pages(lambda n:page(1) if n==1 else dict(page(2),**change),2013,2013)
    def test_no_cross_year_loss(self):
        result={};p=Probe('runups')
        with patch.object(o,'get',side_effect=o.RateLimited('pause')),patch.object(o.time,'sleep'):
            o.update_water(p,result)
        self.assertFalse(result)
        self.assertEqual(p.status()['status'],'failed')
    def test_foreign_keys_and_origin_day(self):
        r=o.observation(runup());e=event()
        self.assertEqual(o.link([r],[e])[5506],[r])
        for wrong in [dict(t='2013-09-25T00:00:00Z'),dict(ncei=3),dict(wave={'id':5507,'valid':4}),
                      dict(wave={'id':5506,'valid':3})]:
            self.assertFalse(o.link([r],[dict(e,**wrong)]))
        self.assertFalse(o.link([r],[e,e]))
    def test_noaa_explicit_id_with_missing_time(self):
        item=dict(id=5506,year=2013,month=9,day=24,earthquakeEventId=10039,eqMagMw=7.7,
                  eventValidity=4,causeCode=3,publish=True,latitude=25.18,longitude=62.26)
        for change in [{},dict(earthquakeEventId=11111),dict(year=2012),dict(eqMagMw=5.8),dict(causeCode=7)]:
            e=event();del e['wave'];Pool([e]).supplement('waves',[dict(item,**change)])
            self.assertEqual('wave'in e, not change)
        e=event();del e['wave']
        Pool([e,e]).supplement('waves',[item])
        self.assertNotIn('wave',e)
