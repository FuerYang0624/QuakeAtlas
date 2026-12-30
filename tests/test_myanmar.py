"""One collection links distinct events, not revisions of one waveform."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import myanmar as m

class TestCatalogue(unittest.TestCase):
    def test_waveform_series(self):
        rows=m.load()
        self.assertEqual(len(rows),86)
        self.assertEqual(sum(row[4] for row in rows),5495)
        self.assertEqual([n for n,_,_,code,_ in rows if not code],[1,2,3,4,5,6,7,8,10])
        self.assertEqual(rows[-1][1:4],['20220228_0754',98833,'cuiibu'])
        for i,j,bad in [(0,0,2),(0,2,rows[1][2]),(0,3,'bogus'),(0,1,'20160231_1414'),
                        (8,3,'../../'),(8,3,rows[13][3]),(12,4,-1),(12,4,1001)]:
            with self.subTest(i=i,j=j):
                incorrect=[list(r)for r in rows];incorrect[i][j]=bad
                self.assertRaises(ValueError,m.validate,incorrect)
        d={m.PREFIX+suffix:dict(kind='data',events=[],title='Related Data for: '+m.TITLE)
           for _,_,_,suffix,_ in rows if suffix}
        d[m.PAPER]=dict(kind='article',events=[])
        d[m.SUPP]=dict(kind='data',events=[],title='Electronic Supplements for: '+m.TITLE)
        out={}
        obj=m.generate(d,out.__setitem__)
        self.assertEqual(obj['article'],m.PAPER)
        self.assertEqual(len(out[m.CSV].splitlines()),87)
        self.assertIn('10.21979/n9/cuiibu',out[m.CSV])
        d.pop(m.SUPP)
        self.assertEqual(m.generate(d,self.fail),{})

    def test_restricted_files_and_mixed_ids(self):
        data=dict(status='OK',data={'persistentUrl':'https://doi.org/'+m.SUPP,
            'latestVersion':dict(versionState='RELEASED',license={'name':'CC BY-NC 4.0'},files=[{'restricted':False}])})
        self.assertEqual(len(m.dataset(data,m.SUPP)),1)
        self.assertRaises(ValueError,m.dataset,data,m.PAPER)
        data['data']['latestVersion']['files'][0]['restricted']=True
        self.assertRaises(ValueError,m.dataset,data,m.SUPP)
