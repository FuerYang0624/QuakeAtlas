"""Synthetic publisher records. No network is required for validation."""
import unittest,sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import copernicus as cop
from metadata import merge
from update import Probe

P='10.5194/egusphere-2026-3133'
A='10.5194/se-17-1123-2026'
D='10.5194/essd-2026-123'
X='10.48550/arxiv.2607.01234'
def listing(key,external=''):
    return f"""<div class="paperlist-object">
      <div class="published-date">18 Oct 2026</div>
      <a href="{cop.address(key)}" class="article-title">Near-field measurements</a>
      <div class="citation">{'External preprint server' if external else 'Journal'}, https://doi.org/{external or key}, 2026</div>
      <div class="short_summary"><div class="content">The waveform of the 2026 earthquake.</div></div></div>"""
def record(key,journal):
    return f"""<meta name="citation_title" content="Near-field measurements">
    <meta name="citation_journal_title" content="{journal}"><meta name="citation_doi" content="{key}">
    <meta name="citation_author" content="Lee, D."><meta name="citation_author" content="Chen, A.">
    <meta name="citation_publication_date" content="2026/10/18">
    <meta name="citation_abstract" content="Abstract. {'Instrumental records. '*6}">"""

class Publisher(unittest.TestCase):
    def test_listing(self):
        self.assertEqual(cop.listing(listing(A),'se')[0][A]['date'],'2026-10-18')
        self.assertEqual(cop.listing(listing(P),'nhess')[1],1)
        self.assertIn(D,cop.listing(listing(D),'essd')[0])
        self.assertEqual(cop.listing(listing(D).replace('earthquake','weather station'),'essd')[0],{})
    def test_identity(self):
        with self.assertRaises(ValueError):cop.listing(listing(A),'os')
        with self.assertRaises(ValueError):cop.listing(listing(A).replace('se.copernicus.org','example.org'),'se')
        with self.assertRaises(ValueError):cop.listing(listing(A).replace(A,D),'se')
        with self.assertRaises(ValueError):cop.detail(A,record(P,'Solid Earth'))
        with self.assertRaises(ValueError):cop.detail(A,record(A,'Ocean Science'))
        with self.assertRaises(ValueError):cop.address('10.5194/os-20-85-2026/../../')
        with self.assertRaises(ValueError):cop.address('10.5194/egusphere-egu26-4321')
    def test_kinds_and_sources(self):
        for key,journal,kind in [(A,'Solid Earth','article'),(P,'EGUsphere','preprint'),(D,'Earth System Science Data Discussions','preprint')]:
            p=cop.detail(key,record(key,journal))
            self.assertEqual(p['kind'],kind)
            self.assertEqual(p['journal'],journal)
            self.assertEqual(p['id'],key)
            self.assertEqual(len(p['authors']),2)
            self.assertNotIn('Abstract.',p['_abstract'])
            self.assertNotIn('waveform',p['_abstract'])
    def test_external_preprint(self):
        data,n=cop.listing(listing(P,X),'se')
        self.assertEqual(len(data),1)
        key=next(iter(data))
        p=cop.detail(key,record(X,'EGUsphere'),data[key]['external'])
        self.assertEqual((p['id'],p['basis'],p['journal']),(X,'seen','arXiv'))
        self.assertNotIn('10.5194',key)
        first=dict(p,basis='posted',sources=['arXiv'],date='2026-07-01')
        for identity in (merge(first,p),merge(p,first)):
            self.assertEqual(identity['date'],'2026-07-01')
        with self.assertRaises(ValueError):cop.detail(key,record(P,'EGUsphere'),X)
    @patch('copernicus.time.sleep',return_value=None)
    def test_incremental(self,_):
        with patch.dict(cop.LISTS,{'se':'https://se.copernicus.org/'},clear=True),patch('copernicus.get',side_effect=[listing(A),record(A,'Solid Earth'),listing(A)])as net:
            one=Probe('egujournals')
            state=cop.monitor(one,{})
            two=Probe('egujournals')
            self.assertEqual(len(one.rows),1)
            self.assertEqual(cop.monitor(two,state),state)
            self.assertEqual(len(two.rows),0)
            self.assertEqual(net.call_count,3)
    @patch('copernicus.time.sleep',return_value=None)
    def test_retry(self,_):
        with patch.dict(cop.LISTS,{'se':'https://se.copernicus.org/'},clear=True),patch('copernicus.get',side_effect=[listing(A),cop.RateLimited(),listing(A),record(A,'Solid Earth')]):
            one=Probe('egujournals')
            state=cop.monitor(one,{})
            self.assertIn(A,state['pending'])
            two=Probe('egujournals')
            self.assertEqual(cop.monitor(two,state)['pending'],{})
            self.assertEqual(len(two.rows),1)

if __name__=='__main__':unittest.main()
