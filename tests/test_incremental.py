"""End-to-end linking, preservation and safe fallback, without network calls."""
import sys,unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from library import *
import apply_notes
from china import whu_details
from versions import infer_links
from notes import reusable

def fixture(key,kind,title,event=2,authors=('A. Example','M Prober')):
    return dict(id=key,kind=kind,events=[event],proof=['test'],date='2026-02-07',added='2026-03-01',
        title=title,authors=list(authors),journal='Journal',sources=['Crossref'],tags=['source'],
        _abstract=' '.join('word'+str(i)for i in range(100)))

class Future(unittest.TestCase):
    def test_new_locality_without_manual_edit(self):
        # No entry for this town in the manual list.
        pool=Pool()
        def register(day):
            pool.add('cenc',[dict(id='synthetic'+str(day),time=f'2023-06-{day:02} 06:38:00',magnitude=5.2,
              latitude=33.2,longitude=106.8,depth=13,location='甘肃省东溪源县')])
        register(4)
        events=pool.finish([])
        ix=Index(events)
        p=dict(title='2023年东溪源地震震源反演',date='2024-02-01')
        self.assertEqual(list(ix.assign(p)),[1])
        self.assertFalse(ix.assign(dict(p,date='2023-05-01')))
        register(7)
        ix=Index(pool.finish([]))
        self.assertFalse(ix.assign(p))
        dated=dict(p,title='2023年6月7日东溪源地震震源反演')
        self.assertEqual(list(ix.assign(dated)),[2])
    def test_method_and_acronyms(self):
        self.assertIn('GNSS',terms('高频GNSS同震观测'))
        self.assertIn('Back-projection',terms('P-wave backprojection'))
        self.assertIn('InSAR',terms('Coseismic motion from InSAR'))
        self.assertNotIn('InSAR',terms('Dynamics inferred from NISAR offsets'))
        self.assertNotIn('GPS',terms('CGPSLab'))
    def test_journal_identifier(self):
        p={'id':'10.13203/example'}
        body='<meta name="dc.identifier" content="10.13203/EXAMPLE"><meta name="citation_online_date" content="2026-06-05"><meta name="citation_authors" content="甲名, 乙名，丙名，">'
        whu_details(p,body)
        self.assertEqual(p['authors'],['甲名','乙名','丙名'])
        self.assertEqual(p['date'],'2026-06-05')
        with self.assertRaises(ValueError):whu_details(dict(id='10.13203/new'),body)
    def test_years_and_length_units(self):
        self.assertEqual(YEAR.findall(fold('2026 M w 7.5 Off-Iwate')),['2026'])
        self.assertEqual(YEAR.findall('2026 M w 7.0 rupture at 2000 km'),['2026'])
        self.assertEqual(YEAR.findall('2025 M 8.8 mainshock 2010米'),['2025'])
        self.assertEqual(YEAR.findall('2024 m 6.8 mainshock 2000 m'),['2024'])
    def test_more_precise(self):
        a=fixture('10.8888/sample','article','Rupture test')
        b=dict(a,date='2026',basis='published')
        self.assertEqual(merge(b,dict(a,basis='online'))['date'],'2026-02-07')

class Versions(unittest.TestCase):
    def test_whitespace(self):
        a=fixture('10.8888/a','preprint','A source model from the 2025 M8.8 earthquake and tsunami')
        b=fixture('10.8888/b','article',a['title'].replace('M8','M 8'),authors=('Example, A','M Prober'))
        c=fixture('10.8888/c','data',a['title'])
        self.assertEqual(len(grouped({x['id']:x for x in [a,b,c]})),2)
    def test_unique_high_confidence_match(self):
        a=fixture('10.8888/a','preprint','A model of the 2026 earthquake from tsunami waveforms')
        b=fixture('10.8888/b','article','The 2026 earthquake model from tsunami waveforms')
        for bogus in (dict(b,events=[3]),dict(b,authors=['B. Else']),dict(b,_abstract='Numbers only.')):
            records={x['id']:x for x in [a,bogus]}
            infer_links(records)
            self.assertEqual(len(grouped(records)),2)
        c=dict(b,id='10.8888/c')
        records={x['id']:x for x in [a,b,c]}
        infer_links(records)
        self.assertNotIn('inferred',a)
        del records[c['id']]
        infer_links(records)
        merged=grouped(records)
        self.assertEqual(len(merged),1)
        self.assertEqual(merged[0]['id'],b['id'])
        self.assertEqual(merged[0]['versions'][0]['id'],a['id'])
        self.assertEqual(merged[0]['versions'][0]['inferred'],b['id'])

class Recovery(unittest.TestCase):
    def test_partial_ai_failure(self):
        p=fixture('10.8888/a','article','Measurements of the earthquake by GPS')
        metadata={p['id']:public(p)}
        state={}
        with tempfile.TemporaryDirectory()as d,ExitStack()as stack:
            for k in ('TODO','DONE'):stack.enter_context(patch.object(apply_notes,k,Path(d)/k))
            todo=apply_notes.stage({p['id']:p},[p['id']],state,10)
            self.assertEqual(len(todo),1)
            apply_notes.integrate(metadata,state,todo,{})
            self.assertEqual(metadata[p['id']]['title'],p['title'])
            self.assertEqual(state['pending'],{p['id']:0})
            self.assertEqual(state['ai']['state'],'skipped')
            apply_notes.integrate(metadata,state,todo,{apply_notes.note_key(p):{'translation':'利用GPS观测地震'}})
            self.assertEqual(metadata[p['id']]['translation'],'利用GPS观测地震')
            self.assertNotIn('_abstract',metadata[p['id']])
            self.assertEqual(state['pending'],{})
    def test_unfounded(self):
        p={'title':'Slip from ground observations','_abstract':'The geodetic observations favor a shallow slip model. '*3}
        for title in ('利用SWOT的同震位移','首次测量某地震','2026年地面位移'):
            self.assertFalse(reusable({'translation':title},p))
        self.assertNotIn('zh',reusable({'zh':'采用GNSS的震源模型','en':'The source model uses GNSS.'},p))
if __name__=='__main__':unittest.main()
