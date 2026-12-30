"""Do not assign one satellite frame to a single shock in a sequence."""
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch,Mock
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import coseis as cs

A,B='us6000t7zc','us6000t7zp'
NAME='S1-COSEIS_SAR-A-R-033-tops-20260625_20260618-224236-00069W_00010N-PP-4449-v1_0_0'
FOLDER='2026/m_75_20_km_w_of_catia_la_mar_venezuela_'+B

def sample():
    def origin(i,day):
        return dict(event_id=i,time=f'2026-06-{day}T11:12:00Z',usgs_url=cs.USGS+i,
                    latitude=10.,longitude=-67.,magnitude=7.5)
    raw=dict(base_url=cs.ROOT,schema_version='1.0.0',updated='2026-07-01T01:02:03Z',
             events=[origin(B,24),origin(A,23)])
    path='HISTORIC_EVENTS/'+FOLDER+'/'+NAME+'/'+NAME+'.nc'
    f=dict(name=NAME,path=path,url=cs.ROOT+path,browse_url=cs.ROOT+path[:-2]+'png',
           track=33,orbit_direction='ascending',pre_date='2026-06-18',post_date='2026-06-25',
           contributing_events=[dict(event_id=B,role='doublet partner'),dict(event_id=A,role='mainshock')])
    raw['events'][0]['products']={'archive':{'sar':[f]}}
    return raw,f

class Coseis(TestCase):
    def test_shared_file_and_stable_ids(self):
        raw,f=sample();data=cs.parse(raw,{f['path']:123})
        self.assertEqual(data['frames'][0]['bytes'],123)
        self.assertEqual(list(data['frames'][0]['roles']),[A,B])
        events=[dict(id=8,solutions={})]
        pending=[dict(**s,solutions={'usgs':dict(id=i,**s)})for i,s in data['origins'].items()]
        for _ in range(2):cs.promote(events,pending,data)
        self.assertEqual([e['id']for e in events],[8,9,10])
        self.assertTrue(events[-1]['viaCoseis'])
        by={}
        with patch.object(cs,'read',return_value=data):
            stats=cs.generate(events,by)
        self.assertEqual((stats['radar'],stats['shared'],stats['events']),(1,1,2))
        self.assertEqual(by[9],by[10])
        self.assertEqual(by[9]['coseis'][0]['shared'],[[9,'mainshock'],[10,'doublet partner']])

    def test_reject_wrong_id_and_origin(self):
        data=cs.parse(sample()[0]);s=data['origins'][B]
        for patching in [dict(id='us60001234'),dict(t='2026-06-24T11:13:00Z'),dict(lat=13.),dict(m=6.)]:
            events=[]
            cs.promote(events,[dict(**s,solutions={'usgs':{**s,'id':B,**patching}})],data)
            self.assertFalse(events)
        self.assertTrue(cs.matches(s,{**s,'t':'2026-06-24T11:12:12Z'}))

    def test_reject_drift_and_unsafe_assets(self):
        for change in [dict(track=34),dict(orbit_direction='descending'),dict(post_date='2026-06-26'),
                       dict(path='../../img.nc'),dict(browse_url='https://example.com/bad.png'),
                       dict(url='https://example.com/'+NAME+'.nc'),dict(name='../../'+NAME),
                       dict(contributing_events=[dict(event_id=B,role='mainshock')]*2),
                       dict(contributing_events=[dict(event_id=A,role='mainshock')])]:
            raw,f=sample();f.update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):cs.parse(raw)
        raw,f=sample();raw['events'][1]['time']='2026-06-26T23:00:00Z'
        with self.assertRaises(ValueError):cs.parse(raw)

    def test_optical_windows(self):
        raw,f=sample()
        name='S2-COSEIS_OPT-'+B+'-20260624T111200-20260801_20251201-00067W_00010N-118e-v1_0_0'
        path='HISTORIC_EVENTS/'+FOLDER+'/'+name+'/'+name+'.nc'
        item=dict(name=name,path=path,url=cs.ROOT+path,resolution_m=30.,
                  pre_dates=['2025-12-01','2026-06-21'],post_dates=['2026-06-25','2026-08-01'],
                  contributing_events=f['contributing_events'])
        raw['events'][0]['products']['archive']['optical']=[item]
        u=cs.parse(raw)['frames'][1]
        self.assertEqual(u['optical'],['2026-06-21','2026-06-25'])
        self.assertNotIn('preview',u)
        item['pre_dates'][1]='2026-06-26'
        with self.assertRaises(ValueError):cs.parse(raw)

    def test_stale_or_cut_response_does_not_replace_inventory(self):
        raw,f=sample()
        for stamp,scale in [('2026-07-02T00:00:00Z',1),('2026-06-30T23:00:00Z',2)]:
            data=cs.parse(raw);data['updated']=stamp;data['frames']*=scale
            dest={};probe=Mock()
            with patch.object(cs,'get',return_value=raw),patch.object(cs,'read',return_value=data):
                with self.assertRaises(ValueError):cs.update(probe,dest)
            self.assertEqual(dest,{})
            probe.accept.assert_not_called()
