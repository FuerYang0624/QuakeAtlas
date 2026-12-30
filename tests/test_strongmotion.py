"""ESM records are not epicentres, accelerograms, or personal access rights."""
from pathlib import Path
from unittest.mock import patch
from unittest import TestCase
from datetime import datetime,timezone
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import strongmotion as sm
from update import Probe

KEY='INT-20230206_0000008'
HDR=sm.FIELDS.lower().replace(',',';')+'\n'
SAMPLE=sm.COLUMNS+f'\n{KEY}|2023-02-06T01:17:35|37.2186|37.0726|9|ISC|7.7|mw|RCMT|TURKEY\n'
CSV=HDR+(f'{KEY};TK;4614;37;37\n'*2+f'{KEY};AB;4614;37.2;37.1\n')
E=dict(id=2609,t='2023-02-06T01:17:33Z',lat=37.22,lon=37.05,m=7.8)
YEAR=datetime(2023,3,2,tzinfo=timezone.utc)

class StrongMotion(TestCase):
    def test_distinct_network_station(self):
        counts=sm.station_table(CSV,[KEY])
        self.assertEqual(counts[KEY],dict(records=3,networks={'AB':1,'TK':1}))
        for invalid in ('', 'Not available', CSV.replace('TK','<x>'),CSV.replace(KEY,'IT-2012-0010'),
                        CSV.replace('37.2','nan')):
            with self.assertRaises(ValueError):sm.station_table(invalid,[KEY])
    def test_identity_rejects_ambiguous_doublets(self):
        v=sm.origins(SAMPLE,2023)[KEY]
        self.assertEqual(sm.match([E],[v]),{2609:v})
        self.assertEqual(sm.match([E,dict(E,id=3)],[v]),{})
        self.assertEqual(sm.match([E],[v,dict(v,id='INT-20230206_0000222')]),{})
        for wrong in (dict(v,lon=38),dict(v,t='2023-02-06T01:18:00Z'),dict(v,m=6.1)):
            self.assertEqual(sm.match([E],[wrong]),{})
        for bad in (SAMPLE.replace(KEY,'x&y='),SAMPLE.replace('2023-02','2021-02'),SAMPLE+'\n'+SAMPLE,SAMPLE.replace('37.2186','999')):
            with self.assertRaises(ValueError):sm.origins(bad,2023)
    @patch('strongmotion.time.sleep')
    @patch('strongmotion.now',return_value=YEAR)
    def test_public_access_and_failure_retention(self,_,__):
        out={}
        with patch.object(sm,'read',return_value=[]),patch.object(sm,'get',side_effect=[SAMPLE,CSV]) as query:
            p=Probe('esm');sm.update(p,out,[E])
            self.assertEqual(p.status()['status'],'ok')
            self.assertEqual(query.call_args_list[1].args[1]['eventid'],KEY)
            self.assertEqual(out['esm'][0]['records'],3)
        with patch.object(sm,'read',return_value=out['esm']):
            by={};self.assertEqual(sm.generate([E],by),dict(indexed=1,matched=1,stations=2,records=3))
            self.assertEqual(by[E['id']]['esm']['stations'],2)
            for missing in ('Gateway failed',HDR,None,sm.RateLimited('60')):
                result={};p=Probe('esm')
                with patch.object(sm,'get',side_effect=[SAMPLE,missing]):sm.update(p,result,[E])
                self.assertNotEqual(p.status()['status'],'ok')
                self.assertEqual(out,result)
    @patch('strongmotion.time.sleep')
    @patch('strongmotion.now',return_value=YEAR)
    def test_year_boundary_and_rotation(self,_,__):
        groups=['INT-20220206_'+str(i).zfill(7) for i in range(17)]
        rows=[SAMPLE.splitlines()[1].replace('2023-02-06',f'2022-02-{day:02d}').replace(KEY,x)for day,x in enumerate(groups,1)]
        history=[dict(E,id=i,t=f'2022-02-{i:02d}T01:17:35Z')for i in range(1,18)]
        first=sm.COLUMNS+'\n'+'\n'.join(rows)
        p=Probe('esm');result={}
        with patch.object(sm,'read',return_value=[]),patch.object(sm,'get',side_effect=[None,first,HDR]):
            sm.update(p,result,history,True)
            self.assertTrue(p.problems)
            self.assertEqual(p.priority['offset'],14)
        with patch.object(sm,'read',return_value=[]),patch.object(sm,'get',side_effect=[SAMPLE,first,HDR]) as request:
            p=Probe('esm',p.status());sm.update(p,{},history,True)
            self.assertEqual(len(request.call_args.args[1]['eventid'].split(',')),3)
            self.assertEqual(p.priority['year'],2021)
            self.assertEqual(p.priority['offset'],0)
