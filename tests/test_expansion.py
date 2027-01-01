"""Origin, archive and public-source boundaries. No network or repository access."""
import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from fetch import now,iso,BJ,timedelta
import catalogue,metadata,scope_filter,live_events,origin,cloud_plan,regional_models
import directories,observatories,serials,update

class OriginChecks(unittest.TestCase):
    def packet(self,mag=7.1):
        at=now()-timedelta(minutes=2)
        us=dict(id='test-large',properties=dict(type='earthquake',place='Test Island',mag=mag,
                  magType='mw',time=int(at.timestamp()*1000)),geometry=dict(coordinates=[166.,-10.,16.]))
        cn=dict(id='CC.test',latitude=-10.,longitude=166.,depth=15,magnitude=mag,
                location='瓦努阿图',time=at.astimezone(BJ).strftime('%Y-%m-%d %H:%M:%S'))
        return dict(at=iso(now()),feeds=dict(usgs=[us],cenc=[cn]))

    def test_no_double_event_and_idempotent_replay(self):
        data=self.packet()
        quake,=live_events.identify([],[],data)
        self.assertEqual(set(quake['solutions']),{'usgs','cenc'})
        self.assertEqual(quake['id'],1)
        self.assertEqual(live_events.identify([quake],[],data),[])
        self.assertEqual(live_events.fingerprint(data),live_events.fingerprint(dict(data,at='other time')))
        self.assertNotEqual(live_events.fingerprint(data),live_events.fingerprint(self.packet(7.4)))
        self.assertFalse(live_events.identify([],[],self.packet(4.7)))
    def test_reserve_promotion_reuses_checked_id(self):
        data=self.packet()
        old=catalogue.solution('usgs',data['feeds']['usgs'][0])
        reserve=[dict(solutions={'usgs':dict(old,m=5.3)})]
        quake,=live_events.identify([],reserve,data)
        self.assertIs(quake,reserve[0])
        self.assertEqual(quake['m'],7.1)
    def test_feed_freshness(self):
        source=dict(type='FeatureCollection',metadata=dict(count=1,generated=0),features=[])
        with patch.object(live_events,'get',return_value=source):
            with self.assertRaises(ValueError):live_events.usgs()
        with patch.object(live_events,'usgs',side_effect=TimeoutError),patch.object(live_events,'quakes',return_value=self.packet()['feeds']['cenc']):
            self.assertEqual(list(live_events.capture()['feeds']),['cenc'])
    def test_push_boundary(self):
        self.assertTrue(origin.allowed('data/works/a.jsonl','literature'))
        self.assertFalse(origin.allowed('data/works/a.jsonl','events'))
        self.assertTrue(origin.allowed('data/events.jsonl','events'))
        self.assertTrue(origin.substantive(['data/events.jsonl']))
        self.assertFalse(origin.substantive(['data/status.json','data/leads.jsonl','data/reserve.jsonl']))
        for path in ('.cache/raw/papers.json','repo_key','data/works/secret.jsonl','data/observations/../key','tools/update.py'):
            self.assertFalse(origin.allowed(path,'literature'))
    def test_server_does_not_displace_cloud_archive(self):
        at=now()
        state=dict(at=iso(at),deep=iso(at),originCheck=iso(at),runs=[dict(at=iso(at-timedelta(hours=3)),event='schedule')])
        choice=lambda:cloud_plan.choose('schedule',False,False,state,at,lambda:state['at'])
        self.assertEqual(choice(),'refresh')
        state['runs'][0]['at']=iso(at-timedelta(minutes=50))
        self.assertEqual(choice(),'skip')
        state['deep']=iso(at-timedelta(hours=23))
        self.assertEqual(choice(),'refresh')

class EarlierStudies(unittest.TestCase):
    def test_archived_small_requires_evidence_on_next_refresh_too(self):
        def old(n,mag):
            return dict(solutions={'usgs':dict(id=n,t='2008-09-08T02:03:04Z',lat=30,lon=104,m=mag,type='mw',z=5,place='Sichuan, China')})
        small=old('example',5.3)
        self.assertEqual(catalogue.Pool([small]).finish([]),[])
        small.update(id=6000,discovered='10.1016/example')
        self.assertEqual(catalogue.Pool([small]).finish([]),[small])
        strong=old('strong',6.5)
        self.assertEqual(catalogue.Pool([strong]).finish([]),[strong])
    def test_legacy_formats(self):
        c=dict(id='122604A',t='2004-12-26T00:58:53Z',lat=3.,lon=96.,m=9.1,center=[4.,95.,23.],shift=120)
        self.assertTrue(directories.valid('gcmt',c))
        self.assertFalse(directories.valid('gcmt',dict(c,id='122504A')))
        raw='<table id="earthquake-catalog"><tbody><tr><td><a href="/seismes/events/2004/suma04361/event.html" target=_blank>2004/12/26 00:58:50</a></td><td>9.0</td><td>+3.3</td><td>+96.78</td><td>10.0 Sumatra</td></tr></tbody></table>'
        self.assertEqual(directories.geoscope(raw,2004)[0]['z'],10.)
        with self.assertRaises(ValueError):directories.geoscope(raw.replace('/2004/','/2005/'),2004)
    def test_nied_short_path_checks_day_and_filename(self):
        doc="""<table><tr><th>日時</th><th>マグニチュード</th><th>デジタルデータ</th></tr>
        <tr><td>2008/06/14 08:43</td><td>岩手</td><td>7.2</td>
        <td><a name="degital_data" data-name="src_nied_080614Iwate-Miyagi-Nairiku_v3.txt">TXT</a></td>
        <td><a href="/ja/inversion/Iwatemiyaginairiku_080614/inversion/">説明</a></td></tr></table>"""
        item,=regional_models.japan(doc)
        self.assertEqual(item['t'],'2008-06-13T23:43:00Z')
        for bad in (doc.replace('_080614/','_080615/'),doc.replace('080614I','0614I')):
            with self.assertRaises(ValueError):regional_models.japan(bad)
    def test_unknown_measurement_is_never_a_tide_gauge(self):
        row=dict(publish=True,doubtful='n',sourceEventValidity=4,sourceCauseCode=1,earthquakeEventId=6657,
            tsunamiEventId=2487,year=2005,month=3,day=28,id=26959,typeMeasurementId=-1)
        item=observatories.observation(row)
        self.assertEqual(item[6],-1)
        self.assertIsNone(item[9])
        with self.assertRaises(ValueError):observatories.observation(dict(row,typeMeasurementId=628))
    def test_language_and_scope(self):
        self.assertTrue(metadata.supported_language('article','汶川地震震源反演','zh-Hans'))
        self.assertTrue(metadata.supported_language('article','Source model of the Iwate earthquake','en'))
        self.assertFalse(metadata.supported_language('article','Earthquake catalogue','fr'))
        self.assertFalse(metadata.supported_language('article','Перемещения при землетрясении'))
        self.assertTrue(metadata.supported_language('report','津波による浸水調査','ja'))
        self.assertTrue(metadata.supported_language('data','地震のデータ','ja'))
        self.assertEqual(metadata.clean_magnitude('昆仑山口西Mem>Ssub>8.1地震'),'昆仑山口西MS8.1地震')
        self.assertEqual(scope_filter.reason(dict(kind='data',title='Predicting aftershock bearing displacements of mainshock-damaged highway bridges')), 'application')
    def test_secondary_cn_window_keeps_last_success_on_failure(self):
        p=update.Probe('domestic',dict(regional={'extended':dict(checked='2020-01-01T00:00:00Z')}))
        def lookup(probe,venues,start,end):
            if len(venues)==2:probe.issue('incomplete issue page');return
            return {k:['2026-11-05']for k in venues}
        with patch.object(update,'issue_window',side_effect=lookup):update.domestic_issues(p,False,0)
        summary=p.status()['regional']
        self.assertEqual(summary['recent']['journals']['S4306544030']['count'],1)
        self.assertEqual(summary['extended']['checked'],'2020-01-01T00:00:00Z')

if __name__=='__main__':unittest.main()
