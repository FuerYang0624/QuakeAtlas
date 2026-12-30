"""Exercise real agency inventories and synthetic malformed responses offline."""
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import geodata as g, observables, scope_filter
from library import jsonlines
from update import Probe

class Releases(TestCase):
    def test_archive(self):
        folder='20260624_Venezuela_EQ/'
        key='Displacements/NISAR/A61_displacement-cm-v2.tif'
        xml=('<ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/"><Name>aria-share</Name>'
             f'<Prefix>{folder}</Prefix><IsTruncated>false</IsTruncated>'
             f'<Contents><Key>{folder}{key}</Key><Size>127</Size></Contents></ListBucketResult>')
        self.assertEqual(g.aria_page(folder,xml)['files'],{key:127})
        for broken in (xml.replace('false','true'),xml.replace('aria-share','other'),
                       xml.replace('127','-2'),xml.replace('<Key>','<Key>abc'),'<error/>'):
            with self.assertRaises(ValueError):g.aria_page(folder,broken)
        for bad in ('../x.tif','   /report.kml','gps/x.exe','gps//x.tif','Displacements/./test.tif',
                    'Displacements/%2e/X.grd','GPS/a?token=x.txt','Displacements/S1-COSEIS_SAR-a.nc',
                    'GPS/dpm.zip','landslide/displacements.tif','DIST-HLS/VEG-ANOM.tif','_work/gps.zip'):
            self.assertFalse(g.geodetic(bad),bad)
        self.assertEqual(g.role('GPS/positions/a.tseries'),'gnss')
        self.assertEqual(g.role('Displacements/A065_north_1asec.grd'),'aux')
        self.assertEqual(g.role('Displacements/S1/A067_RNG.tif'),'offset')
        self.assertEqual(g.role('Displacements/S1/A067_UNW.tif'),'sar')
        self.assertEqual(g.role('SRL-Data_Mine/Readme.txt'),'docs')

    def test_confirmation(self):
        cases={'a':('2026-06-24',1),'b':('2026-06-24',2)}
        self.assertEqual(g.bind({'a':'2026-06-24','b':'2026-06-24'},cases),[1,2])
        for bad in ({'a':'2026-06-23'},{'c':'2026-06-24'},{}):
            with self.assertRaises(ValueError):g.bind(bad,cases)
        match={'left':'a','right':'b'}
        def auto(names,day='20260624'):
            return g.compatible(day+'_Venezuela_EQ/',{'frames':names},match,cases)
        self.assertEqual(auto(['left']),[1])
        self.assertFalse(auto(['left','right']))
        self.assertFalse(auto(['x']))
        self.assertFalse(auto([]))
        self.assertFalse(auto(['left'],'20260625'))

    def test_landing(self):
        code='2026-001-C'
        listing=f'<tr><td>地震</td><td><a href="./tech_data/{code}/{code}-lp.html">link</a></td></tr>'
        self.assertEqual(g.catalog_gsi(listing),[code])
        self.assertFalse(g.catalog_gsi(listing.replace('地震','火山')))
        body='<td>10.57499/RESEARCH_2026_001</td><a href="download-e.html">terms</a>'
        self.assertTrue(g.gsi_page(code,body,{'doi':'10.57499/research_2026_001'})['direct'])
        with self.assertRaises(ValueError):g.gsi_page(code,body,{'doi':'10.57499/research_2026_002'})
        with self.assertRaises(ValueError):g.gsi_files('<a href="data/term_of_use.txt">terms</a>')
        self.assertEqual(g.gsi_files('<a href="data/model.dat">Model</a>'*2),1)

    def test_failed_catalogues_are_never_committed(self):
        for source in g.FILES:
            buf={}
            with patch.object(g,'get',return_value='<body>Incomplete</body>'):
                with self.assertRaises(ValueError):g.refresh(Probe(source),buf,False)
            self.assertEqual(buf,{})

    def test_timeout_preserves_pages(self):
        old=g.read(g.FILES['gsi'])
        with patch.object(g,'catalog_gsi',return_value=old['catalog']), patch.object(g.time,'sleep'), \
             patch.object(g,'get',side_effect=['index',TimeoutError(),TimeoutError()]):
            buf={};probe=Probe('gsi')
            g.refresh(probe,buf,True)
            self.assertEqual(buf['gsi'],old)
            self.assertTrue(probe.problems)
            self.assertTrue(probe.rotation)

    def test_sources(self):
        by={}
        result=g.generate(list(jsonlines(g.DATA/'events.jsonl')),by)
        self.assertGreaterEqual(result['gsi']['sets'],19)
        self.assertGreaterEqual(result['aria']['sets'],28)
        self.assertEqual(by[3309]['aria'][0]['shared'],[3309,3310])
        self.assertEqual(by[3309]['aria'],by[3310]['aria'])
        self.assertTrue(any('NISAR/'in p for p,_,_ in by[3309]['aria'][0]['files']))
        self.assertTrue(any('SRL-Data_Mine/'in p for a in by[1895]['aria']for p,_,_ in a['files']))
        self.assertTrue(any(a.get('doi')=='10.57499/research_2026_001' for a in by[3145]['gsi']))
        self.assertFalse(any('-COSEIS_'in p for x in by.values() for a in x.get('aria',[])for p,_,_ in a['files']))

    def test_methods_without_earthquake_in_title(self):
        title='Three-dimensional deformation and its uncertainty derived by integrating multiple SAR data analysis methods'
        self.assertEqual(observables.measure(scope_filter.norm(title)),'geodesy')
        self.assertFalse(observables.measure('rescue and evacuation using sar data'))
        for x in g.read(g.CONFIG/'selected.json'):
            if 'GSI'in x['sources']:
                self.assertEqual(scope_filter.reason(x),'',x['id'])
