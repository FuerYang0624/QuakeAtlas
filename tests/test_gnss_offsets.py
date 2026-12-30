"""Actual NGL releases plus small synthetic offset and failure fixtures."""
import sys, unittest
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import gnss_offsets as g
from catalogue import jsonlines
from update import Probe

TABLE='20250907/us6000qw60_24hr.txt'
MAP='20250907/MapOffsets_M8.8_us6000qw60_5min.png'
PAGE=f'<a href="/news_items/{TABLE}">Download</a><img src="/news_items/{MAP}">'
RAW=' '.join(g.HEADER)+'\n============\nAB12 171.0 53 .003 -.004 .5 .001 .002 .003\nCD34 -178 57 0 .001 3 .0001 .01 .01\n'
SPEC={'aliases':{},'special':{}}

class Offsets(unittest.TestCase):
    def test_calculation_excludes_up(self):
        self.assertEqual(g.summarize(RAW),{'rows':2,'site':'AB12','horizontalMM':5.0})
        for invalid in ('',RAW.replace('de(m)','de(mm)'),RAW.replace('.003','NaN'),
                        RAW.replace('CD34','AB12'),RAW.replace('.0001','-.0001'),
                        RAW.replace('-178 57','-178 132'),RAW.replace(' .5 ', ' ')):
            with self.assertRaises(ValueError):g.summarize(invalid)

    def test_files_and_owners(self):
        keys=g.catalogue(PAGE+PAGE+'<img src="https://test.invalid/news_items/'+MAP+'">')
        self.assertEqual(set(keys),{TABLE,MAP})
        for key in ['20260231/us6000aaa1.txt','20240101/../file.txt','20250102/MapOffsets_a.png#x',
                    '20240101/foo.txt','20230201/a b.png']:
            self.assertFalse(g.item(key))
        snap={'links':keys,'tables':{TABLE:g.summarize(RAW)}}
        for owners in ({},{'us6000qw60':('2025-10-20',4)},{'us6000qw60':('2022-01-01',4)}):
            dst={}
            self.assertEqual(len(g.inventory(snap,SPEC,owners,dst)['review']),2)
            self.assertFalse(dst)
        by={}
        stats=g.inventory(snap,SPEC,{'us6000qw60':('2025-07-29',4)},by)
        self.assertEqual((len(by[4][g.SOURCE]),stats['rows']),(2,2))
        snap['links'].append('20250907/us6000xx11.txt')
        self.assertIn(MAP,g.inventory(snap,SPEC,{'us6000qw60':('2025-07-29',4)},{})['review'])

    def test_preserve_on_failed_or_short_download(self):
        snapshot={'links':g.catalogue(PAGE),'tables':{TABLE:g.summarize(RAW)}}
        for failure in (TimeoutError(),g.RateLimited(),RAW.split('CD34')[0]):
            p=Probe(g.SOURCE);out={}
            with patch.object(g,'read',side_effect=[snapshot,SPEC]),patch.object(g.time,'sleep'),patch.object(g,'get',side_effect=[PAGE,failure]):
                g.refresh(p,out,True)
            self.assertTrue(p.problems)
            self.assertEqual(out[g.SOURCE],snapshot)
        with patch.object(g,'read',return_value=snapshot),patch.object(g,'get',return_value='not an inventory'):
            with self.assertRaises(ValueError):g.refresh(Probe(g.SOURCE),{},True)

    def test_public_doublets_and_alias(self):
        by={}
        summary=g.generate(list(jsonlines(g.DATA/'events.jsonl')),by)
        self.assertGreaterEqual(summary['tables'],19)
        self.assertGreaterEqual(summary['figures'],24)
        self.assertGreaterEqual(summary['events'],21)
        self.assertTrue(any(d['role']=='table' for d in by[1994][g.SOURCE]))
        for event,other in [(3309,3310),(3310,3309)]:
            row=next(d for d in by[event][g.SOURCE] if d['role']=='combined')
            self.assertIn(other,row['shared'])
            self.assertNotIn('rows',row)
        for event,key in [(2609,'us6000jllz'),(2612,'us6000jlqa')]:
            entries=by[event][g.SOURCE]
            self.assertTrue(any(len(r['shared'])==2 and r['role']=='pair'for r in entries))
            self.assertTrue(any(key in r['file'] and r['shared']==[event] for r in entries))
            self.assertFalse(any(r['role']=='table' and key not in r['file'] and r['date']=='2023-02-13'for r in entries))
        self.assertTrue(any(d['role']=='network' for d in by[3086][g.SOURCE]))
