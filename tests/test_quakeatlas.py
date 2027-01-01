"""Offline regressions. Fixtures describe behaviour and are never published as papers."""
import unittest,sys,tempfile
from pathlib import Path
from unittest.mock import patch
from datetime import datetime,timezone
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import update
from catalogue import Pool,DATA,jsonlines,cases
from associate import Index,topics
from intake import collect
from metadata import crossref,doi,valid_date,legal_url,merge,openalex,arxiv,record
from library import public,grouped,commit_works,files
from notes import clean_output
from build import pub_day

class Associations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.ix=Index(list(jsonlines(DATA/'events.jsonl')))
    def assign(self,title,abstract='',date='2026-12-29'):
        return list(self.ix.assign(dict(title=title,_abstract=abstract,date=date)))
    def test_reports_and_deposits_cannot_reuse_another_tsunami_in_same_state(self):
        from associate import date_describes_origin
        title='On the gigantic southeast Alaska landslide-generated tsunami of 10 August 2025 and its failure to reach the north coast of British Columbia'
        self.assertTrue(date_describes_origin(title))
        for typ in ['data','report','article']:
            self.assertFalse(self.ix.assign(dict(title=title,kind=typ,date='2026-01-05')))
        stale=record('DataCite','10.60825/agsp-ja69','report',title,['A Researcher'],
                     'Fisheries and Oceans Canada','2026-11-18','published')
        stale.update(events=[3131],proof=['标题地名 · 年份'])
        self.assertFalse(collect([stale],self.ix))
        self.assertEqual(stale['events'],[3131])
        self.assertFalse(date_describes_origin('Ground deformation analyses, Sulawesi, Indonesia (2018-12-21)'))
        self.assertFalse(date_describes_origin('Satellite image acquired on 10 August 2025, Alaska earthquake'))
        self.assertTrue(date_describes_origin('Seismic observations of the 11 March 2011 Tohoku earthquake'))
        self.assertIn(277,self.ix.assign(dict(title='Model for the 11 March 2011 Tohoku earthquake',kind='data',date='2020-02-04')))
    def test_anchors(self):
        for title,want in [
          ('2026年甘肃会宁5.8级地震破裂过程',[3417]),
          ('Rupture imaging of the 2026 Baqing earthquake',[3387]),
          ('2025 Mw 8.8 Kamchatka earthquake tsunami recorded by SWOT',[3145]),
          ('Postseismic deformation of the 2025 Sagaing Myanmar earthquake',[3086]),
          ('2018 Hualien earthquake',[1585]),('2024 Hualien earthquake',[2828]),
          ('2019 Mw 4.9 Le Teil earthquake',[1966]),
          ('The 2011 Tohoku earthquake and tsunami',[277])]:
            with self.subTest(title=title):self.assertEqual(self.assign(title),want)
    def test_other_sequence_in_same_country_and_year(self):
        from associate import sequence_interval,explicit_dates
        heading='The seismic sequence of 30th May–9th June 2016 in the geothermal site of Torre Alfina (central Italy)'
        self.assertEqual(sequence_interval(heading,explicit_dates(heading)),('2016-05-30','2016-06-09'))
        self.assertNotIn(1310,self.assign(heading))
        self.assertIsNone(sequence_interval('Observations from 30 May–9 June 2016',explicit_dates(heading)))
    def test_date_and_location(self):
        from associate import explicit_dates,day_variants
        self.assertFalse(explicit_dates('The Mw 6.8 March 2011 Tarlay earthquake'))
        self.assertFalse(explicit_dates('The 2025-02-31 earthquake'))
        self.assertEqual(explicit_dates('24 August and 30 October 2016'),{'2016-08-24','2016-10-30'})
        self.assertEqual(explicit_dates('2014年5月30日盈江6.1级地震'),{'2014-05-30'})
        self.assertIn('2016-11-14',day_variants(self.ix.e[1350]))
        for title,ids in [
            ('The 17 December 2016 Solomon Islands Mw 7.9 earthquake',[1379]),
            ('The 8 December 2016 Solomon Islands Mw 7.8 earthquake',[1374]),
            ('The 19 October 2020 Mw 7.6 Shumagin earthquake',[2125]),
            ('The 29 May 2012 Emilia earthquake',[527]),
            ('The 4 February 2018 Hualien earthquake in Taiwan',[1578]),
            ('2014年5月30日盈江6.1级地震波研究',[944]),
            ('The 21 August 2021 Guizhou earthquake',[2291]),
            ('The 10 August 2025 Sındırgı earthquake',[3154]),
            ('The 10 August 2025 and 27 October 2025 Sındırgı earthquakes',[3154,3199]),
            ('Earthquakes of 24 August and 30 October 2016 in Central Italy',[1310,1342]),
            ('The 26 and 30 October 2016 Central Italy earthquakes',[1341,1342]),
            ('Seismic data after the 6 February 2023 earthquakes in Hatay',[2609,2612]),
            ('The 20 February 2023 Defne aftershock in Turkey',[2620]),
            ('Urban damage in Hatay after the 2023 Turkish earthquake doublet',[2609,2612]),
            ('Geomagnetic effect of the earthquakes with Mw = 7.5–7.8 in Turkey on February 6, 2023',[2609,2612]),
            ('The 2023年2月6日MW7.5 Elbistan地震地表破裂带分布特征',[2612]),
            ('Landslide-induced tsunami in Alaska on 10 August 2025',[])]:
            with self.subTest(title=title):self.assertEqual(set(self.assign(title)),set(ids))

    def test_doublet_on_two_distinct_days(self):
        for t,expected in (
            ('The 2011 Kermadec doublet',{364,421}),
            ('The 2026 Muradiye earthquake doublet, eastern Türkiye',{3419,3474}),
            ('2026年土耳其穆拉迪耶双震的破裂特征',{3419,3474}),
            ('Coseismic slip of the July 6, 2011 Kermadec earthquake',{364}),
            ('The 21 December 2026 Muradiye earthquake',{3474}),
            ('The December 19, 2026 Muradiye earthquake',{3419})
        ):
            with self.subTest(t=t):self.assertEqual(set(self.assign(t)),expected)

    def test_doublets(self):
        self.assertEqual(set(self.assign('Backprojection of the 2023 Kahramanmaras earthquake doublet')),{2609,2612})
        self.assertEqual(set(self.assign('2026 Venezuela earthquakes')),{3309,3310})
    def test_competing_rupture_hypotheses(self):
        self.assertEqual(set(self.assign('A sustained rupture in the 2026 Mw 7.6 Venezuela earthquake')),{3309,3310})
        self.assertEqual(set(self.assign('Slow cascaded rupture of the 2026 Mw 7.5 Venezuela earthquake')),{3309,3310})
        self.assertFalse(self.assign('The 1967 Caracas earthquake in Venezuela'))
        self.assertFalse(self.assign('The 20 January 2026 Mw 7.5 Venezuela earthquake'))

    def test_engineering_notes(self):
        from china import iem_records,iem_note
        title='2026年10月22日西藏巴青7.0级地震强震动数据应急产出'
        links=iem_records('<a href="/zxgl/info?id=4402">'+title+'</a><a href="//bad.invalid/zxgl/info?id=4401">'+title+'</a><a href="/zxgl/info?id=4400">地震应急处置会议</a>')
        self.assertEqual(list(links),['iem-4402'])
        body='<title>'+title+' 中国地震局工程力学研究所</title><span>发布时间： 2026-10-24</span><div class="format_cont">'+'强震动观测资料及说明。'*15+'联系 demo@example.org</div>'
        p=iem_note(links['iem-4402'],body)
        self.assertEqual(p['kind'],'report')
        self.assertNotIn('@',p['_abstract'])
        self.assertEqual(list(self.ix.assign(p)),[3387])
        with self.assertRaises(ValueError):iem_note('https://bad.invalid/zxgl/info?id=1234',body)
        with self.assertRaises(ValueError):iem_records('<p>Unavailable</p>')

    def test_comparison_order(self):
        a=self.assign('The 2026 M w 7.5 Off-Iwate earthquake following the 2011 Tohoku earthquake')
        self.assertEqual(a[0],3270)
    def test_earlier_earthquakes(self):
        for title,key in [
            ('The 2008 Wenchuan earthquake in Sichuan','usp000g650'),
            ('The 2004 Sumatra earthquake revisited in 2012','official20041226005853450_30'),
            ('2001年昆仑山口西地震同震位移场','usp000asvm'),
            ('Rupture of the 2002 Denali earthquake','ak002e435qpj')]:
            with self.subTest(title=title):
                self.assertEqual(self.assign(title),[self.ix.bykey[key]])
        self.assertFalse(self.assign('The 2008 Wenchuan earthquake in Sichuan',date='2008-03-01'))
    def test_negative(self):
        for name in ['Economic earthquake in 2023 Turkey','The 1999 Chi-Chi earthquake in Taiwan','The 1994 Northridge earthquake revisited in 2012','Solar tsunami of 2011 over Japan','The 2019 Huining earthquake','Tourism in Baqing, 2026']:
            with self.subTest(title=name):self.assertFalse(self.assign(name))
        self.assertFalse(self.assign('2026 Baqing earthquake',date='2026-09-01'))
        self.assertFalse(self.assign('2026 Venezuela election analysis'))
    def test_undated_earthquake_needs_more_than_a_region(self):
        self.assertEqual(self.assign('Local air pollution in Sanliurfa-Türkiye after Kahramanmaras earthquakes'),[2609,2612])
        self.assertFalse(self.assign('The tsunami in Aceh',date='2014-01-01'))
        self.assertFalse(self.assign('Structure of the seismically active Kachchh region',date='2022-01-01'))
        self.assertEqual(self.assign('Geodetic analysis of the 2020 Kachchh earthquake',date='2022-01-01'),[3482])
        self.assertEqual(self.assign('Postseismic slip of the Lushan M_s7.0 earthquake',date='2015-12-30'),[683])
        self.assertEqual(self.assign('Satellite data for the Tohoku-Pacific Ocean earthquake',date='2012-04-26'),[277])

    def test_calendar_formats(self):
        from associate import explicit_dates
        for day in ('04/25/2015','25.04.2015','25-04-2015'):
            self.assertEqual(explicit_dates(day),{'2015-04-25'})
            self.assertEqual(self.assign('The Gorkha, Nepal earthquake of '+day),[1078])
        self.assertFalse(explicit_dates('04/05/2015'))
        self.assertFalse(explicit_dates('31/02/2015'))

    def test_unconfirmed_is_separate_until_evidence_arrives(self):
        from leads import available
        from unittest.mock import patch
        ix=self.ix
        with patch.object(ix,'leads',{}):
            p=dict(id='10.1234/example',kind='article',basis='issued',date='2021-06',journal='Example',
                   title='Earthquake response from dense array data in Kutch',_abstract='Private excerpt.')
            self.assertFalse(ix.assign(p))
            test=lambda w,blocked={}:list(available(ix.leads,w,ix.e.values(),blocked,[]))
            self.assertEqual(len(test({})),1)
            self.assertNotIn('_abstract',test({})[0])
            self.assertFalse(test({p['id']:p}))
            self.assertFalse(test({}, {p['id']:'withdrawn'}))
            self.assertFalse(test({'10.1234/equivalent':p}))

    def test_automatic_recheck_prioritises_never_requested_dois(self):
        from leads import available,due
        p=dict(id='10.1234/old',kind='article',title='Older earthquake response study',events=[3482],
               journal='Example',date='2020-11',checkedAt='2026-12-29T01:00:00Z')
        v=dict(p,id='10.1234/new',title='New earthquake response study')
        v.pop('checkedAt')
        self.assertEqual(due([p,v],{},1),[v['id']])
        marker='2026-12-29T03:00:00Z'
        new=list(available({}, {},self.ix.e.values(),{},[p,v],{v['id']:marker}))
        self.assertEqual(due(new,{},1),[p['id']])
        self.assertEqual(due(new,{p['id']:p},2),[v['id']])
        self.assertFalse(list(available({}, {p['id']:p},self.ix.e.values(),{v['id']:{}},new)))

    def test_methods(self):
        self.assertIn('bp',topics('Teleseismic back-projection of the main shock'))
        self.assertIn('tsunami',topics('Tsunami propagation and InSAR displacements'))
        self.assertIn('geodesy',topics('Tsunami propagation and InSAR displacements'))
        self.assertIn('swot',topics('SWOT ocean altimetry'))
        self.assertIn('source',topics('Finite-fault source inversion'))
    def test_rolling_queries(self):
        items=list(jsonlines(DATA/'events.jsonl'))
        q0=update.retrospective(items,self.ix,0)
        self.assertNotEqual(q0,update.retrospective(items,self.ix,3))
        self.assertTrue(5<=len(q0)<=11)
        self.assertEqual(len(set(q0)),len(q0))
        queries={name for t in range(12) for name,y in update.retrospective(items,self.ix,t*3)}
        for text in ['Baqing','Huining','会宁','巴青','Kamchatka','Venezuela']:
            self.assertTrue(any(text in q for q in queries),text)
    def test_idempotent_backfill(self):
        p=record('Crossref','10.9999/test','article','Rupture of the 2026 Baqing earthquake',['A Author'],'Journal','2026-12-10','online')
        prior=collect([p],self.ix)
        self.assertFalse(p.get('events'))
        prior[p['id']]['added']='2026-12-11'
        after=collect([p.copy(),p.copy()],self.ix,prior.copy())
        self.assertEqual(len(after),1)
        self.assertEqual(after[p['id']]['events'],[3387])
        self.assertEqual(after[p['id']]['added'],'2026-12-11')

class ManualTracking(unittest.TestCase):
    def test_track_is_idempotent_and_preserves_rotations(self):
        import focus
        pool=Pool(list(jsonlines(DATA/'events.jsonl')))
        first=focus.select(pool,'QA-03387')
        same=focus.select(pool,'https://earthquake.usgs.gov/earthquakes/eventpage/us6000u43g/executive')
        self.assertIs(first,same)
        watch=[['us6000u43g','Baqing'],['us7000u61t','Huining']]
        (query,since,n),new=focus.prepare(pool,first,'巴青',watch)
        self.assertEqual((query,since,n),('巴青 2026 地震','2026-01-01',3387))
        self.assertEqual(new,watch+[['us6000u43g','巴青']])
        self.assertEqual(focus.prepare(pool,same,'巴青',new)[1],new)
        self.assertEqual(focus.prepare(pool,same,'',new)[1],new)
        with self.assertRaises(ValueError):focus.prepare(pool,same,'Baqing&other')
    def test_verify_agency_before_admitting_small_events(self):
        import focus
        pool=Pool()
        row=dict(type='Feature',id='us12345678',geometry={'coordinates':[103.,36.,11.]},
                 properties=dict(type='earthquake',mag=4.2,time=1768000000000,place='12 km W of Example, China'))
        with patch.object(focus,'get',return_value=row)as call:
            for ref in ['https://example.org/eventpage/us12345678','QA-123','us1234567&format=json']:
                with self.assertRaises(ValueError):focus.select(pool,ref)
            call.assert_not_called()
            with self.assertRaises(ValueError):focus.select(pool,'us12345679')
            with patch.object(focus,'get',return_value={**row,'properties':{**row['properties'],'type':'explosion'}}):
                with self.assertRaises(ValueError):focus.select(pool,'us12345678')
            t=focus.select(pool,row['id'])
            (_,_,n),new=focus.prepare(pool,t,'Example',[])
            self.assertEqual(new,[['us12345678','Example']])
            self.assertEqual([e['id']for e in pool.finish([])],[n])
            self.assertIs(t,focus.select(pool,'QA-00001'))
            self.assertEqual(call.call_count,2)
            self.assertEqual(call.call_args.args[0],focus.USGS)

class Identity(unittest.TestCase):
    def test_new_and_revised_events(self):
        p=Pool()
        def us(code,time,mag):
            return dict(id=code,properties=dict(type='earthquake',place='Synthetic region',time=time,mag=mag,magType='mw'),geometry=dict(coordinates=[143,34,18]))
        tm=1577836800000
        p.add('usgs',[us('fixture1',tm,7.1)])
        out=p.finish([])
        self.assertEqual(len(out),1)
        p=Pool(out)
        p.add('usgs',[us('fixture1',tm,7.2),us('fixture2',tm-86400000,6.8)])
        p.add('emsc',[dict(properties=dict(time='2020-01-01T00:00:01Z',lat=34.1,lon=143.1,mag=7.3,unid='fixture3'))])
        a=p.finish([])
        self.assertEqual([(e['id'],e['m'])for e in a],[(1,7.2),(2,6.8)])
        self.assertIn('emsc',a[0]['solutions'])
    def test_filters(self):
        pool=Pool()
        pool.add('cenc',[dict(time='2022-01-01 00:05:00',longitude=115,latitude=29,depth=13,magnitude=m,id=str(m),location='江西省') for m in [4.5]])
        e=pool.finish([])[0]
        self.assertTrue(e['cn'])
        self.assertEqual(e['t'],'2021-12-31T16:05:00Z')
        pool.add('usgs',[{'properties':{'type':'quarry blast'}}])
        self.assertEqual(len(pool.finish([])),1)
    def test_tsunami(self):
        pool=Pool()
        p=dict(id=123,time='2015-02-01 08:03:02',latitude=33,longitude=144,depth=20,magnitude=8.0,location='日本')
        pool.add('cenc',[p])
        row=dict(year=2015,month=2,day=1,hour=0,minute=3,second=2,latitude=33,longitude=144,eqMagnitude=8,causeCode=1,eventValidity=1,id=33)
        pool.supplement('waves',[row])
        self.assertNotIn('wave',pool.finish([])[0])
        pool.supplement('waves',[dict(row,eventValidity=4)])
        self.assertEqual(pool.finish([])[0]['wave']['id'],33)

class Publications(unittest.TestCase):
    def test_formats(self):
        self.assertEqual(doi('https://doi.org/10.9999/TeST'),'10.9999/test')
        self.assertFalse(doi('https://else.invalid/10.bad/'))
        self.assertFalse(legal_url('javascript:alert(document.title)'))
        self.assertFalse(legal_url('https://secret@example.org/'))
        self.assertFalse(valid_date('2025-02-29'))
        self.assertEqual(valid_date('2020-02-29'),'2020-02-29')
        self.assertEqual(pub_day({'date':'2026-12-10','basis':'seen'}),'')
        self.assertEqual(pub_day({'date':'2026-12-10','basis':'registered'}),'')
    def test_explicit_version(self):
        p=dict(id='10.9999/demo',authors=['Ada Example'],kind='article',title='An illustrative paper on the earthquake source',date='2025-01-04',added='2025-02-01',events=[3],proof=['标题地名'],sources=['Crossref'],tags=['source'])
        old=dict(p,id='10.9999/pre',kind='preprint',title='Earlier form of this paper',date='2024-12-02',added='2024-12-10',related=[p['id']])
        both=grouped({o['id']:o for o in (p,old)})
        self.assertEqual(len(both),1)
        self.assertEqual(both[0]['id'],p['id'])
        self.assertEqual(both[0]['added'],'2024-12-10')
        self.assertEqual(both[0]['changed'],'2025-02-01')
        self.assertEqual(both[0]['versions'][0]['id'],old['id'])
        dataset=dict(old,kind='data')
        self.assertEqual(len(grouped({o['id']:o for o in (p,dataset)})),2)
    def test_source_record(self):
        a={'DOI':'10.9999/example','type':'journal-article','published-online':{'date-parts':[[2026,6,2]]},'published':{'date-parts':[[2027]]},'title':['<i>Earthquake</i> source of the 2011 event'],'container-title':['Geophysical journal'],'abstract':'X'*100}
        p=crossref(a)
        self.assertEqual(p['date'],'2026-06-02')
        self.assertEqual(p['basis'],'online')
        self.assertNotIn('<',p['title'])
        p['_private']='never publish'
        self.assertNotIn('_abstract',public(p))
        with tempfile.TemporaryDirectory()as folder:
            commit_works({p['id']:p},folder=Path(folder))
            x=files(Path(folder))[p['id']]
            self.assertTrue(x['abstractAvailable'])
            self.assertNotIn('_abstract',x)
            self.assertNotIn('_private',x)
        self.assertIsNone(openalex({'is_retracted':True}))
        self.assertIsNone(crossref(dict(a,title=['Correction to an earthquake study'])))
    def test_preprints(self):
        a=crossref({'DOI':'10.31223/example','type':'posted-content','posted':{'date-parts':[[2026,5,3]]},'title':['The earthquake source of an event']})
        self.assertEqual(a['journal'],'EarthArXiv')
        self.assertEqual(a['kind'],'preprint')
        data='<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>https://arxiv.org/abs/2601.00123v2</id><title>A study of earthquakes</title><published>2026-01-01T01:20:21Z</published></entry></feed>'
        self.assertEqual(list(arxiv(data))[0]['id'],'10.48550/arxiv.2601.00123')
    def test_arxiv_announcement_dates_and_replacements(self):
        def item(version,kind,day):
            body=f"""<feed xmlns="http://www.w3.org/2005/Atom" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:arxiv="http://arxiv.org/schemas/atom">
              <id>http://rss.arxiv.org/atom/physics.geo-ph</id><entry>
              <id>oai:arXiv.org:2601.00123v{version}</id><title>A study of earthquakes, version {version}</title>
              <arxiv:announce_type>{kind}</arxiv:announce_type><dc:creator>A. Example, B. Example</dc:creator>
              <published>2026-01-{day}T00:00:00-04:00</published>
              <updated>2026-12-29T13:00:00Z</updated><arxiv:DOI>10.1234/article</arxiv:DOI>
              </entry></feed>"""
            return list(arxiv(body))[0]
        v1=item(1,'new','01');v2=item(2,'replace-cross','29')
        self.assertEqual(v1['authors'],['A. Example','B. Example'])
        self.assertEqual(v1['related'],['10.1234/article'])
        self.assertEqual(v2['basis'],'seen')
        self.assertEqual(v2['updated'],'2026-01-29')
        v1.update(zh='旧稿',en='Previous version',_abstract='old'*80,model='Qwen')
        for p in (merge(v1,v2),merge(v2,v1)):
            self.assertEqual((p['date'],p['basis'],p['revision']),('2026-01-01','posted',2))
            self.assertTrue(p['url'].endswith('/2601.00123v2'))
            self.assertNotIn('zh',p)
            self.assertNotIn('_abstract',p)
        with self.assertRaises(ValueError):list(arxiv('<feed><entry><id>other</id></entry></feed>'))
    def test_meeting_and_legacy_discussion_papers(self):
        def work(key,title='Ground deformation during the earthquake'):
            return crossref({'DOI':key,'type':'posted-content','posted':{'date-parts':[[2026,5,3]]},'title':[title]})
        self.assertEqual(work('10.5194/egusphere-egu26-1234')['kind'],'conference')
        self.assertEqual(work('10.5194/egusphere-egu2020-1234')['journal'],'EGU General Assembly 2020')
        self.assertIsNone(work('10.5194/egusphere-egu26-1234-supplement'))
        self.assertIsNone(work('10.5194/nhess-2026-12-rc1'))
        self.assertEqual(work('10.5194/nhessd-3-675-2015')['kind'],'preprint')
        self.assertEqual(work('10.36227/techrxiv.1234567/v1')['journal'],'TechRxiv')
        self.assertIsNone(work('10.31223/example','Earthquake and tsunami – ERRATUM'))
        self.assertIsNone(work('10.31223/example','WITHDRAWAL – duplicate registration of earthquake research'))
        self.assertIsNotNone(work('10.31223/example','Appropriate withdrawal of tsunami warnings after an earthquake'))
        from metadata import oa_alerts
        self.assertEqual(oa_alerts({'doi':'https://doi.org/10.5555/test','is_retracted':True}),{'10.5555/test':{'source':'OpenAlex'}})
        self.assertFalse(oa_alerts({'doi':'10.5555/test','is_retracted':'false'}))
        self.assertFalse(oa_alerts({'is_retracted':True}))

    def test_guarded_notes(self):
        p={'title':'The 2011 earthquake in Japan'}
        m='2011年日本地震\n这是一段未经原始摘要核对的研究结论，既不应展示也不应成为网站的双语导读。\nA summary missing its source should never appear in the index.'
        self.assertNotIn('zh',clean_output(m,p,'Qwen'))
        self.assertNotIn('translation',clean_output('2012年日本地震',p,'Qwen'))
        self.assertIn('translation',clean_output('2011年日本地震',p,'Qwen'))
    def test_outage(self):
        old={'success':'2026-10-10T12:34:56Z'}
        p=update.Probe('arxiv',old);p.issue(TimeoutError())
        self.assertEqual(p.status()['success'],old['success'])
        self.assertEqual(p.status()['status'],'failed')
        p.accept([])
        self.assertEqual(p.status()['status'],'partial')
if __name__=='__main__':unittest.main()
