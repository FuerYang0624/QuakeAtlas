"""Keep sample labels tied to the source table, even when UI sorting changes."""
import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from library import CONFIG,read,table_proof

class TableCases(unittest.TestCase):
    def test_one_based(self):
        self.assertEqual(table_proof('表 1',[83,16]),['表 1 · 样本行 1','表 1 · 样本行 2'])
        for table,rows in [('表 1',[]),('表 0',[2]),('表 1',[2,3,2])]:
            with self.assertRaises(ValueError):table_proof(table,rows)
    def test_summit_collapse_is_not_south_flank_mainshock(self):
        from associate import volcano_only
        e={'solutions':{'usgs':{'id':'hv70116556'}}}
        self.assertTrue(volcano_only(e,{'title':'Seismicity in the 2018 Kilauea caldera collapse'}))
        self.assertTrue(volcano_only(e,{'title':'Piton de la Fournaise, 2007','_abstract':'Similar to the 2018 Kilauea collapse'}))
        for title in ['2018 Hawaii earthquake','4 May 2018 rupture at Kilauea','Kilauea M6.9 earthquake','Hawaii earthquake of May 4, 2018']:
            self.assertFalse(volcano_only(e,{'title':title}))
        self.assertFalse(volcano_only({'solutions':{}},{'title':'Another caldera collapse'}))
    def test_consistency(self):
        entries={x['id']:x for x in read(CONFIG/'selected.json',[]) if 'sampleTable'in x}
        for x in entries.values():table_proof(x['sampleTable'],x['attach'])
        for key,n,ordinal in [('10.1002/2016ja023511',28,28),('10.1093/gji/ggz081',20,7)]:
            keys=entries[key]['attach']
            self.assertEqual(len(keys),n)
            self.assertEqual(keys[ordinal-1],'us100068jg')
