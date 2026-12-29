"""Scientific quality gates for the versioned set of short-period BP examples."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import ruptures as rp

class Profiles(unittest.TestCase):
    def setUp(self):
        self.series=list(rp.jsonlines(rp.FILE))

    def test_presence_and_parallel_peaks(self):
        rp.validate(self.series)
        self.assertEqual(3190,sum(len(s['points'])for s in self.series))
        for x in self.series:
            self.assertEqual(set(range(x['duration']+1)),{p[2]for p in x['points']})
        double=[s['sample'] for s in self.series if len(s['points'])>s['duration']+1]
        self.assertEqual([12,44,46,47],double)
        t=self.series[46]
        self.assertEqual((t['duration'],t['auto'],t['length']),(185,177,464))
        self.assertEqual(self.series[44]['key'],'us6000f4ly')
        self.assertEqual(self.series[48]['key'],'us2000jlfv')

    def test_no_guess_on_duplicate_or_wrong_extent(self):
        x=self.series[0]
        p=x['points'][0]
        p[0]=0;p[1]=0
        with self.assertRaises(ValueError):rp.validate(self.series)
        example={'solutions':{'usgs':{'id':'a','lon':10,'lat':20,'t':'2021-01-01T00:00:00Z','m':8.0}}}
        row=['Event','1','8','2021-01-01T00:00:00','10','20']
        with self.assertRaises(ValueError):rp.identity(row,[example,example])
        self.assertEqual(rp.identity(row,[example]),'a')

    def test_clock_conflicts_are_explicit(self):
        self.assertEqual({r['sample']for r in self.series if 'reported'in r},{11,49,52})
        self.assertEqual(rp.directory(49,'2019-02-22T10:10:17:2'),'201902221017')
        self.assertEqual(rp.directory(14,'2012-04-11T10:43:10.5'),'201204111043')
        self.assertNotEqual(self.series[13]['key'],self.series[14]['key'])
        a,b=rp.publications(self.series)
        self.assertEqual(a['attach'],b['attach'])
        self.assertEqual(len(a['attach']),56)
        self.assertNotEqual(a['kind'],b['kind'])
