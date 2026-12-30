"""Regression cases for independent origins and source-specific pagination."""
import sys,unittest,datetime
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from catalogue import Pool
from update import Probe,dc_stream
from fetch import RateLimited
import directories as d,isc_links

ROW='#EventID|Time|Latitude|Longitude|Depth/km|Author|Catalog|Contributor|ContributorID|MagType|Magnitude|MagAuthor|EventLocationName|EventType\ngfz2023cnwr|2023-02-06T01:17:35.35|37.206|37.028|15.0|||GFZ|gfz2023cnwr|Mw|7.69||Turkey|'
BIB='<html>Search summary:<hr><pre> ISC Event Agency\n<a href=/cgi-bin/web-db-v4?event_id=625613033&out_format=IMS1.0>625613033</a> ISC 2023-02-06 01:17:35 37.22 37.07 9.0 Mw(GCMT) = 7.8    1 TURKIYE</pre><br>DOI: <a href="http://dx.doi.org/10.1029/check">10.1029/check</a> <br></br>\n</html>'
CMT="""<html>Output in CMTSOLUTION format<br><pre>
 PDEW2023  2  6  1 17 34.30  37.2300   37.0200  10.0 0.0 7.8 TURKEY
event name:     202302060117A
time shift:     36.4900
half duration:  18.6000
latitude:       37.5500
longitude:      37.4500
depth:          15.0500
Mrr:      -3.710000e+26
Mtt:      -5.110000e+27
Mpp:       5.480000e+27
Mrt:      -1.410000e+27
Mrp:       1.350000e+27
Mtp:       1.300000e+27
</pre>End of events found with given criteria.</html>"""
def fixture():
    v=dict(id='us0000',t='2023-02-06T01:17:34Z',lat=37.2,lon=37.1,m=7.8)
    return dict(v,id=2609,solutions={'usgs':v})

class Origins(unittest.TestCase):
    def test_station_archives_never_mix_identifiers_models_or_time(self):
        f=d.geoscope_files
        e=fixture();v=dict(e['solutions']['usgs'],z=10)
        prefix='/seismes/events/2023/us0000/'
        samples='/seismes/SEED/G/2023/us0000.data.zip'
        fit='fitP_or_PP_G_20230206_011734_TURKIYE.jpg'
        head='<title>Earthquake description</title><title>Turkey - 2023/02/06 01:17:34&nbsp;UTC | Geoscope</title>'
        def a(link):return '<a href="'+link+'">source</a>'
        doc=head+a(f.BASE+samples)+a(prefix+fit)+a(prefix+'arrival.html')
        valid=f.parse(v,doc)
        self.assertEqual(valid,dict(samples=samples,P=prefix+fit,arrival=prefix+'arrival.html'))
        # Some catalogue pages (e.g. Xizang in October 2026) have a
        # valid source solution but no downloadable station waveforms.
        self.assertEqual(f.parse(v,head+a(prefix+'carte.jpg')+a(prefix+'Schemas_couples_plan.jpg')),
                         {'map':prefix+'carte.jpg','planes':prefix+'Schemas_couples_plan.jpg'})
        for url in ('https://another.example.org'+samples,samples+'?arg=1',samples.replace('us0000','us7777'),
                    prefix+'../fit.jpg',prefix+fit.replace('011734','011735'),
                    prefix+'us0000.pdf','/seismes/SEED/G/2022/us0000.seed.gz'):
            self.assertEqual(f.parse(v,doc+a(url)),valid)
            self.assertFalse(f.valid(v,{'samples':url}))
        for bad in [doc.replace('01:17','01:18'),head+'<!--'+a(samples)+'-->',
                    head+'<script>const test=\''+a(samples)+'\'</script>',
                    doc+a(samples.replace('.data.zip','.seed.gz'))]:
            with self.assertRaises(ValueError):f.parse(v,bad)
        self.assertFalse(f.valid(v,{'plot':prefix+'fit.jpg'}))
        self.assertFalse(f.valid(v,{'samples':samples,'fake':prefix+'fit.jpg'}))
        pool=Pool([e])
        d.attach(pool,'geoscope',[dict(v,files=valid)])
        self.assertEqual(e['geoscope']['files'],valid)
        d.attach(pool,'geoscope',[v])
        self.assertEqual(e['geoscope']['files'],valid)
        d.attach(pool,'geoscope',[dict(v,t='2023-02-06T01:17:35Z')])
        self.assertNotIn('files',e['geoscope'])

    def test_historical_station_waveforms_are_not_the_map(self):
        f=d.geoscope_files
        old=dict(id='japa11070',t='2011-03-11T05:46:23Z')
        u='/seismes/events/2011/japa11070/'
        doc='<title>2011/03/11 05:46:23 UTC</title>'+''.join(
            f'<a HREF="{u}{file}">Details</a>' for file in
            ('gb110700546.pdf','japa11070.pdf','japa11070.html','contenu_du_volume_seed.txt','fit.jpg'))
        self.assertEqual(f.page(old),f.BASE+u+'event.html')
        self.assertEqual(f.parse(old,doc),{'plot':u+'japa11070.pdf','segments':u+'contenu_du_volume_seed.txt',
                                           'arrival':u+'japa11070.html'})

    def test_background_file_discovery_is_bounded_and_conservative(self):
        v=dict(fixture()['solutions']['usgs'],z=10)
        pool=Pool([fixture()]);probe=Probe('geoscope')
        text='<title>2023/02/06 01:17:34 UTC</title><a href="/seismes/SEED/G/2023/us0000.seed.gz">SEED</a>'
        with patch.object(d,'now',return_value=datetime.datetime(2023,4,2)), \
             patch.object(d,'geoscope',return_value=[v.copy()]),patch.object(d.time,'sleep'), \
             patch.object(d,'get',side_effect=['directory',text]):
            d.fetch_geoscope(probe,False,pool)
        self.assertEqual(probe.calls,2)
        self.assertTrue(d.attach(pool,'geoscope',probe.rows))
        repeat=Probe('geoscope')
        with patch.object(d,'now',return_value=datetime.datetime(2023,4,2)), \
             patch.object(d,'geoscope',return_value=[v.copy()]),patch.object(d.time,'sleep'), \
             patch.object(d,'get',side_effect=['directory',TimeoutError()]):
            d.fetch_geoscope(repeat,False,pool)
        self.assertEqual(repeat.status()['status'],'partial')
        self.assertFalse(d.attach(pool,'geoscope',repeat.rows))
        self.assertIn('samples',pool.events[0]['geoscope']['files'])

    def test_geoscope_old_and_new_origins(self):
        template='<table id="earthquake-catalog"><tbody><tr><td><a href="{}" target="_blank">{}</a></td><td>7.7</td><td>37.2</td><td>37.0</td><td>10.1</td><td>Türkiye</td></tr></tbody></table>'
        page=template.format('/scripts/seismes/fiche.php?seis=us6000jllz','2023/02/06 01:17:35')
        v,=d.geoscope(page,2023)
        self.assertEqual(v['id'],'us6000jllz')
        self.assertEqual(v['t'],'2023-02-06T01:17:35Z')
        other=Pool([{'id':17,'solutions':{'usgs':dict(v,id='usother')}}])
        self.assertFalse(d.attach(other,'geoscope',[v]))
        pool=Pool([{'id':17,'solutions':{'usgs':v.copy()}}])
        self.assertEqual(d.attach(pool,'geoscope',[v]),1)
        self.assertEqual(d.attach(pool,'geoscope',[v]),0)
        legacy=template.format('/seismes/events/2011/japa11070/event.html','2011/03/11 05:46:23')
        self.assertEqual(d.geoscope(legacy,2011)[0]['id'],'japa11070')
        for bad in (page.replace('2023/','2022/'),page.replace('us6000jllz','../bogus'),
                    page.replace('</tbody>','<tr></tr></tbody>'),legacy,''):
            with self.assertRaises(ValueError):d.geoscope(bad,2023)

    def test_unique_correspondence_does_not_change_event(self):
        e=fixture()
        v=d.geofon(ROW)[0]
        self.assertEqual(d.attach(Pool([e]),'gfz',[v]),1)
        self.assertEqual(d.attach(Pool([e]),'gfz',[v]),0)
        self.assertEqual({k:x for k,x in e.items()if k!='gfz'},fixture())
        self.assertEqual(d.attach(Pool([fixture(),{'solutions':e['solutions']}]),'gfz',[v]),0)
        self.assertEqual(d.attach(Pool([fixture()]),'gfz',[v,dict(v,id='gfz2023cnxa')]),0)
        for k,x in [('t','2023-02-06T01:18:34Z'),('lat',40),('m',5.1)]:
            self.assertIsNone(d.match(Pool([e]),dict(v,**{k:x})))
        self.assertEqual(d.geofon(ROW+'landslide'),[])
        self.assertEqual(d.geofon(None),[])
        with self.assertRaises(ValueError):d.geofon(ROW.replace('gfz2023cnwr','bad'))
    def test_xml_mechanism_evidence(self):
        tag='<quakeml><event publicID="smi:org/gfz2023cnwr"><preferredFocalMechanismID>smi:org/FocalMechanism/ABC</preferredFocalMechanismID></event></quakeml>'
        self.assertEqual(d.mechanisms(tag),{'gfz2023cnwr'})
        self.assertFalse(d.mechanisms(tag.replace('FocalMechanismID','OriginID')))
        with self.assertRaises(ValueError):d.mechanisms('<!DOCTYPE root>'+tag)
    def test_chronology_and_centroid_are_different(self):
        rows,next_page=d.cmt_page(CMT)
        self.assertEqual(rows[0]['center'],[37.55,37.45,15.05])
        self.assertEqual(rows[0]['lat'],37.23)
        self.assertEqual(rows[0]['t'],'2023-02-06T01:17:34Z')
        self.assertIsNone(next_page)
        more=CMT.replace('End of events found with given criteria.','&start=-4160">More solutions')
        self.assertEqual(d.cmt_page(more)[1],'-4160')
        with patch.object(d,'get',side_effect=[more,more]):
            with self.assertRaises(ValueError):d.fetch_gcmt(Probe('gcmt'))
        with self.assertRaises(ValueError):d.cmt_page(CMT.replace('Mpp:', 'Unknown:'))
    def test_bibliography_and_split(self):
        self.assertEqual(d.bibliography(BIB)[0]['dois'],['10.1029/check'])
        double=BIB[:-7]+BIB[BIB.index('<hr>'):]
        self.assertEqual(len(d.bibliography(double)),1)
        self.assertEqual(d.bibliography(BIB.replace('check</a>','wrong</a>'))[0]['dois'],[])
        with self.assertRaises(ValueError):d.bibliography(BIB.replace('1 TURKIYE','2 TURKIYE'))
        with self.assertRaises(d.SplitRequired):d.bibliography('limited to 500 seismic events')
        start=datetime.date(2023,2,6)
        self.assertIn('00%3A00%3A00',d.bib_url(start,start))
        empty='<html>Search summary: No events with references were found</html>'
        p=Probe('isc')
        with patch.object(d,'get',side_effect=['limited to 500 seismic events',BIB,empty]):
            d.isc_period(p,start,start+datetime.timedelta(days=1))
        self.assertEqual((p.calls,p.total),(2,1))
        with patch.object(d,'get',return_value='incomplete'):
            p=Probe('isc',{'nextQuarter':13})
            with self.assertRaises(ValueError):d.fetch_isc(p)
            self.assertEqual(p.status()['nextQuarter'],13)

class Metadata(unittest.TestCase):
    def test_topic_and_time_checks(self):
        e=fixture()
        e['isc']=d.bibliography(BIB)[0]
        p=dict(id='10.1029/check',kind='article',title='Coseismic slip during the 2023 Mw 7.8 earthquake',date='2024',journal='Geophysical Research Letters')
        ix=SimpleNamespace(context_only={},associations={},candidates=lambda _:[],days={2609:['2023-02-06']},e={2609:e})
        self.assertIn(2609,isc_links.corroborate(p,ix,[2609]))
        for title in ['Mental health after the 2023 Mw 7.8 earthquake','Slip after the 2021 Mw 7.8 earthquake',
                      'Deformation after the 2023 Mw 6.4 earthquake','Earthquake rupture in a subduction zone']:
            self.assertEqual(isc_links.corroborate(dict(p,title=title),ix,[2609]),{})
        ix.context_only={p['id']:'other event'}
        self.assertEqual(isc_links.corroborate(p,ix,[2609]),{})

    def test_cn_citation_needs_matching_venue_and_handle(self):
        import isc_cn
        k='10.6038/cjg2021p0228'
        pair='Shi, Q.-B. and Wei, S.-J., 2021. Multiple point source inversion of the 2016 Kumamoto earthquake, <i>Chinese J. Geophys.,</i> 64, 12, 4378-4393, DOI:'
        html=BIB.replace('DOI:',pair).replace('10.1029/check',k)
        bib=d.bibliography(html)
        row=bib[0]['cn'][0]
        self.assertEqual(row['authors'],['Shi, Q.-B.','Wei, S.-J.'])
        self.assertEqual((row['journal'],row['date']),('地球物理学报','2021'))
        self.assertNotIn('_abstract',row)
        self.assertNotIn('cn',d.bibliography(html.replace(k+'</a>','other</a>'))[0])
        self.assertIsNone(isc_cn.citation('10.11939/jass.2022.611',pair))
        self.assertFalse(isc_cn.accepts(row,['www.geophy.cn.invalid']))
        self.assertFalse(isc_cn.accepts(row,['www.dzxb.org']))
        handle={'handle':k.upper(),'responseCode':1,'values':[{'type':'URL','data':{'value':'https://www.geophy.cn/doi/'+k}}]}
        legacy={'handle':k,'responseCode':1,'values':[{'type':'URL','data':{'value':'<![CDATA[http://www.dizhenxb.org.cn/old]]>\r\n'}}]}
        self.assertEqual(isc_cn.handle_hosts(k,legacy),['www.dizhenxb.org.cn'])
        self.assertFalse(isc_cn.handle_hosts('10.1234/different',handle))
        with patch('isc_cn.get',return_value=handle),patch('time.sleep'):
            q={k:['625613033']}
            probe=Probe('isccn')
            isc_cn.lookup(probe,bib,q)
            self.assertEqual(probe.rows,[row]);self.assertFalse(q)
        with patch('isc_cn.get',side_effect=RateLimited),patch('time.sleep'):
            q={k:['625613033']}
            probe=Probe('isccn')
            isc_cn.lookup(probe,bib,q)
            self.assertIn(k,q);self.assertFalse(probe.rows)
            self.assertEqual(probe.problems,['HTTP 429'])

    def test_building_damage_is_not_a_source_measurement(self):
        import scope_filter as sf
        for title in ['Managed retreat and structural protection following the 2011 Japan tsunami',
                      'Research engagement after disasters: the 2011 earthquake sequence',
                      'Seismic response analysis of a six-story building during the 2012 earthquake',
                      'Building damages detection of the 2023 earthquake using SAR',
                      'Dynamic emergency assessment of earthquake disaster']:
            self.assertTrue(sf.reason(dict(title=title,journal='Geophysical Research Letters',kind='article')),title)
        for title in ['InSAR observations of coseismic deformation and damage during the 2023 earthquake',
                      'Earthquake catalog building for the 2019 sequence',
                      'Pulse characterization and evaluation of the response of buildings for near fault ground motions in an earthquake']:
            self.assertFalse(sf.reason(dict(title=title,journal='Geophysical Research Letters',kind='article')),title)

    def test_doi_timeout_and_queue(self):
        e=fixture()
        e['isc']=d.bibliography(BIB)[0]
        qs=isc_links.queue(isc_links.references([e],[e['isc']]),{},[e],{},[])
        self.assertEqual(qs,{'10.1029/check':['625613033']})
        with patch('isc_links.time.sleep'),patch('isc_links.get',side_effect=RateLimited()):
            with self.assertRaises(RateLimited):isc_links.request(Probe('iscdoi'),qs,[e],'https://example.org','DOI',False)
        self.assertEqual(len(qs),1)
        with patch('isc_links.time.sleep'),patch('isc_links.get',return_value={'message':{'total-results':1,'items':[{'DOI':'10.1029/wrong'}]}}):
            with self.assertRaises(ValueError):isc_links.request(Probe('iscdoi'),qs,[e],'https://example.org','DOI',False)
        self.assertEqual(len(qs),1)
        with patch('isc_links.time.sleep'),patch('isc_links.get',return_value={'message':{'total-results':0,'items':[]}}):
            self.assertEqual(isc_links.request(Probe('iscdoi'),qs,[e],'https://example.org','DOI',False)[1],{'10.1029/check':[2609]})
        self.assertFalse(qs)

    def test_shared_noaa_host_does_not_overlap_or_continue_after_429(self):
        import update
        keys=['significant','waves','runups']
        previous={'success':'2026-01-01T00:00:00Z'}
        tasks={k:Probe(k,previous)for k in keys}
        with patch('update.time.sleep'),patch('update.hazard',side_effect=[[],RateLimited('stop')]) as get, \
             patch('update.observatories.update_water') as water:
            update.noaa_stream(tasks,{})
            self.assertEqual([c.args[0]for c in get.call_args_list],keys[:2])
            water.assert_not_called()
            self.assertEqual(tasks['significant'].status()['status'],'ok')
            self.assertEqual(tasks['waves'].status()['status'],'failed')
            self.assertEqual(tasks['runups'].status()['status'],'deferred')
            self.assertEqual(tasks['runups'].status()['success'],previous['success'])

    def test_datacite_incomplete_page(self):
        with patch('update.get',return_value={'data':[],'meta':{'total':2}}) as fetch,patch('update.time.sleep'):
            p=Probe('dc')
            dc_stream(p)
        self.assertEqual(p.status()['status'],'partial')
        self.assertIn('incomplete page',p.problems)
        self.assertIn('titles.title:"moment tensor"',fetch.call_args.args[1]['query'])
