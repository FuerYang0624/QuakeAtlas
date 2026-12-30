"""The literature-first path must be unique, conservative and replay-safe."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import discover
from associate import Index, mags
from catalogue import Pool, present

def town(ident,stamp='2021-01-02T03:00:00Z',mag=5.7):
    s={'usgs':dict(id=ident,t=stamp,m=mag,type='mww',lat=31.,lon=55.,z=12.,place='20 km SE of Northville, Exampleland')}
    return dict(solutions=s,**present(s))

def study(title='The 2021 Mw 5.7 Northville earthquake',**kw):
    p=dict(id='10.12345/example-study',kind='article',date='2023-05-01',title=title)
    return dict(p,**kw)

class Discover(unittest.TestCase):
    def test_historical_candidates_are_repeatable(self):
        from extend_reserve import extend
        def raw(key,epoch,mag=5.2):
            return dict(id=key,geometry=dict(coordinates=[55.,31.,12.]),
                        properties=dict(type='earthquake',mag=mag,place='Exampleland',time=epoch))
        active=[dict(town('in-catalogue',mag=5.2),id=31)]
        rows=[raw('in-catalogue',1609556400000),raw('same-time',1609556402000),
              raw('out-of-range',1609596400000,4.9),raw('second',1609696400000)]
        first=extend(active,[],rows)
        self.assertEqual(len(first),1)
        self.assertEqual(first[0]['solutions']['usgs']['id'],'second')
        self.assertNotIn('id',first[0])
        previous=discover.persist(first)
        self.assertEqual(discover.persist(extend(active,previous,rows)),previous)

    def test_stable_id_and_replay(self):
        ev=[dict(town('registered','2013-04-01T00:01:00Z',6.9),id=59)]
        waiting=[town('candidate'),town('later','2024-01-02T00:00:00Z')]
        p=study(kind='preprint')
        hits=discover.promote(ev,waiting,[p,p],{})
        self.assertEqual(hits,{60:[p['id']]})
        self.assertEqual(ev[-1]['discovered'],p['id'])
        self.assertEqual(list(Index(ev).assign(p)),[60])
        self.assertEqual(discover.promote(ev,waiting,[p],{}),{})
        stash=discover.persist(waiting)
        self.assertEqual(len(stash),1)
        self.assertEqual(set(stash[0]),{'solutions'})
        pool=Pool(ev+stash)
        self.assertEqual([e['id'] for e in pool.finish([])],[59,60])
        self.assertEqual(len(discover.candidates(pool)),1)
    def test_lower_global_search_floor_keeps_date_requirement(self):
        waiting=town('new',mag=5.2)
        self.assertTrue(discover.eligible(waiting))
        self.assertFalse(discover.eligible(town('small',mag=4.9)))
        self.assertFalse(discover.promote([],[waiting],[study('The 2021 Mw 5.2 Northville earthquake')],{}))
        assertive=study('The 2 January 2021 Mw 5.2 Northville earthquake')
        self.assertEqual(discover.promote([],[waiting],[assertive],{}),{1:[assertive['id']]})
    def test_reject_ambiguous_or_preexisting(self):
        ev=[dict(town('other','2021-02-01T01:20:30Z'),id=24)]
        other=town('candidate')
        self.assertFalse(discover.promote(ev,[other],[study()],{}))
        self.assertFalse(discover.promote([], [other],[study()],{study()['id']:study()}))
        self.assertTrue(discover.promote(ev,[other],[study('The Mw 5.7 Northville earthquake of 2 January 2021')],{}))
    def test_no_invented_doi_or_online_date(self):
        from china import toc,zg_details
        body="""<li class="article_line"><div class="article_title"><a href="zgdz/article/abstract/20250103">
          北区地震与强震地面运动研究</a></div><p class="article_author">甲某，乙某</p>
          <p class="article_position">2025, 41(1):1-12.</p></li>"""
        p=toc(body,'zg')[0]
        self.assertEqual((p['date'],p['id'],p['authors']),('2025','zgdz-20250103',['甲某','乙某']))
        info="""<meta name="citation_title" content="北区地震与强震地面运动研究">
          <meta name="citation_title" content="Earthquakes and strong motion in the northern district">
          <meta name="citation_journal_title" content="中国地震">
          <meta name="citation_abstract_html_url" content="https://example.org/20250103">
          <div class="his">收稿日期:2024-01-01 在线发布日期:2025-03-04</div>"""
        with self.assertRaises(ValueError):zg_details(p,info.replace('20250103','20250105'))
        zg_details(p,info)
        self.assertEqual(p['date'],'2025-03-04')
        self.assertTrue(p['publisherTitle'])
        with self.assertRaises(ValueError):toc(body.replace('zgdz/article','https://example.org/zgdz/article'),'zg')
    def test_depth_missing_not_zero(self):
        from unittest.mock import patch
        import bulletin
        sample='共1条 当前第1页/共1页<tr global_rowindex="2">'+''.join('<td>'+v+'</td>'for v in
            ('1','2018-01-02 09:00:01','105.0','31.0','-','4.3','四川甲县','天然地震'))+'</tr>'
        with patch('bulletin.get',return_value=sample):
            rows,_,_=bulletin.fetch_page(2018,'china',4.0)
        self.assertIsNone(rows[0]['depth'])
    def test_updates_and_withdrawal_replay(self):
        from metadata import crossref_alerts
        from update import screen_notices,Probe
        notice={'DOI':'10.1111/n','update-to':[{'type':'retraction','DOI':'10.1111/q'},{'type':'correction','DOI':'10.1111/g'}]}
        docs={'10.1111/q':{},'10.1111/g':{'inferred':'10.1111/q'}}
        probe=Probe('cr');probe.notices=crossref_alerts(notice)
        self.assertEqual(crossref_alerts({'DOI':'10.1111/t','title':['WITHDRAWN: A study of earthquakes']}),{'10.1111/t':{'source':'title'}})
        self.assertFalse(crossref_alerts({'DOI':'10.1111/t','title':['Earthquakes and shoreline withdrawal']}))
        self.assertEqual(set(probe.notices),{'10.1111/q'})
        alerts=screen_notices(docs,[probe],{},'2026-12-29')
        self.assertEqual(docs,{'10.1111/g':{}})
        self.assertEqual(alerts,{'10.1111/q':{'source':'retraction','notice':'10.1111/n','firstSeen':'2026-12-29'}})
        docs['10.1111/q']={}
        self.assertEqual(screen_notices(docs,[],{'withdrawn':alerts},'2026-12-30'),alerts)
        self.assertNotIn('10.1111/q',docs)

    def test_two_kumamoto_mainshocks_need_event_evidence(self):
        kyushu=[dict(town(key,time,mag),id=i,key=key) for i,key,time,mag in [
          (1,'us20005iis','2016-04-15T16:25:00Z',7.0),
          (2,'us6000tgb9','2026-07-28T07:27:14Z',6.8)]]
        ix=Index(kyushu)
        for place in ('Kumamoto','Hinagu'):
            for year,expected in [('2016',{1}),('2026',{2}),('',set())]:
                p=study(f'Crustal deformation of the {year} {place} earthquake detected by satellite SAR',date='2026-11-10')
                self.assertEqual(set(ix.assign(p)),expected,p['title'])
        for page in [271,273,276,285,289,292,294,298,302]:
            p=study(id='10.4287/jsprs.65.'+str(page),date='2026-11-10')
            self.assertEqual(set(ix.assign(p)),{2})

    def test_title_geography_and_years(self):
        from notes import translated_title,glossary
        title='Satellite observations of the 2010 and 2011 earthquakes'
        self.assertFalse(translated_title('2011年和2010年地震的卫星观测',title))
        self.assertFalse(translated_title('2010年和2011年堪察加地震的卫星观测',title))
        self.assertFalse(translated_title('2010年和2010年和2011年地震的卫星观测',title))
        self.assertFalse(glossary({'title':title,'events':[1]},{1:'Kamchatka=堪察加'}))
        self.assertEqual(glossary({'title':'Rupture of the Kamchatka earthquake','events':[1]},{1:'Kamchatka=堪察加'}),'Kamchatka=堪察加')

    def test_wrong_context(self):
        for p in [study('The 2021 Mw 5.7 Exampleland earthquake'),study('The 2021 M5.7 aftershock near Northville'),
                  study('The 2021 M5.7 Northville earthquake of January 3'),study('The 2021 Mw 5.7 Northville doublet'),study('The 2021 Mw 5.7 Northville earthquake doublet'),
                  study(kind='data'),study(kind='conference'),study(date='2020-07'),study(id='bad-id'),
                  study('The 2021 Mw 5.7 and 2020 Mw 6.3 Northville earthquakes'),
                  study('The 2021 Mw 6.0 Northville earthquake')]:
            with self.subTest(p=p):self.assertFalse(discover.promote([],[town('pending')],[p],{}))
    def test_county_and_fuzzy_magnitude(self):
        pool=Pool()
        pool.add('cenc',[dict(id='CC.short',time='2025-04-08 01:10:00',longitude=104,latitude=36,
            depth=12,magnitude=4.2,location='甘肃省定西市通渭县',domestic=True)])
        self.assertFalse(pool.finish([]))
        p=study('2025年4月8日通渭县4.2级地震的震源机制',date='2025-06')
        waiting=discover.candidates(pool)
        ev=[]
        self.assertEqual(mags('M4．2'),{4.2})
        self.assertTrue(discover.promote(ev,waiting,[p],{}))
        self.assertIn(1,Index(ev).assign(p))
        self.assertEqual(discover.persist(waiting),[])
    def test_below_threshold_must_have_unique_date_for_broad_location(self):
        title='The 2 January 2021 Mw 5.7 earthquake near Exampleland'
        self.assertTrue(discover.promote([],[town('one')],[study(title)],{}))
        self.assertFalse(discover.promote([],[town('one'),town('two')],[study(title)],{}))
