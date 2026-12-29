"""Regression fixtures for repository intake. No public services are called."""
import unittest,sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from update import Probe
from metadata import merge
import earth_archive as ea

def article(number='73',version=2):
    return f"""
    <meta name="DC.Identifier.URI" content="{ea.link(number)}">
    <meta name="DC.Publisher" content="EarthArXiv">
    <meta name="citation_publication_date" content="2025-05-27">
    <meta name="DC.Date.modified" content="2025-08-05">
    <meta name="citation_title" content="Coseismic displacements during a test earthquake">
    <meta name="citation_author" content="Test Author">
    <h2>DOI</h2><p><a>10.31223/X5abc</a></p>
    <p>This is version {version} of this Preprint.</p>
    <p class="preprint-text">The published version of this Preprint is available:
    <a href="https://doi.org/10.1234/paper">https://doi.org/10.1234/paper</a></p>
    <p>Reference doi <a href="https://doi.org/10.1234/ref">https://doi.org/10.1234/ref</a></p>"""

def rss(*nums):
    return '<rss><channel>'+''.join(
        f'<item><link>{ea.link(n)}</link><pubDate>Sat, 14 Jun 2025 08:00:00 +0000</pubDate></item>' for n in nums)+'</channel></rss>'

class Preprints(unittest.TestCase):
    def test_continuous_arrivals_keep_retry_and_old_records_moving(self):
        pending={str(n):'2025-06-'+str(n).zfill(2) for n in range(1,30)}
        order=ea.inspection_order(pending,{'6':3,'7':1},18)
        self.assertEqual(len(set(order)),18)
        self.assertEqual(order[:3],['29','28','27'])
        self.assertEqual(order[3],'7')
        self.assertIn('6',order)
        self.assertIn('1',order)
        self.assertEqual(ea.inspection_order(pending,{},0),[])
        self.assertEqual(ea.inspection_order({'5':'2025-01-01'},{'5':1},4),['5'])
        self.assertEqual(set(ea.inspection_order(pending,{},40)),set(pending))
    @patch('earth_archive.time.sleep')
    def test_budget_carries_unread_ids(self,_):
        p=Probe('eadirect')
        with patch('earth_archive.get',return_value=rss(72,73)),patch('earth_archive.time.monotonic',side_effect=[0,104]):
            state=ea.monitor(p,{},False)
        self.assertEqual(set(state['pending']),{'72','73'})
        self.assertFalse(state['seen'])
        self.assertIn('transfer budget',p.problems)
    def test_link_and_identity(self):
        self.assertEqual(ea.feed(rss(42)),{'42':'2025-06-14'})
        with self.assertRaises(ValueError):ea.feed(rss(42).replace('eartharxiv.org','eartharxiv.org.example.org'))
        with self.assertRaises(ValueError):ea.feed('<!DOCTYPE rss>'+rss(42))
        with self.assertRaises(ValueError):ea.detail('42',article())
        with self.assertRaises(ValueError):ea.link('42/../somewhere')
        with self.assertRaises(ValueError):ea.detail('73',article().replace('10.31223/X5abc','10.5555/not-a-preprint'))
    def test_revisions_and_links(self):
        row,notices=ea.detail('73',article())
        self.assertEqual(notices,{})
        self.assertEqual(ea.detail('73',article().replace('X5abc','osf.io/Abc5D'))[0]['id'],'10.31223/osf.io/abc5d')
        self.assertEqual(row['related'],['10.1234/paper'])
        self.assertEqual((row['id'],row['date'],row['revision'],row['updated']),('10.31223/x5abc','2025-05-27',2,'2025-08-05'))
        prior=dict(row,sources=['Crossref'],date='2025-05-15',revision=1,zh='旧版',added='2025-05-30')
        for new in (merge(prior,row),merge(row,prior)):
            self.assertEqual(new['date'],'2025-05-15')
            self.assertEqual(new['revision'],2)
            self.assertEqual(new['sources'],['Crossref','EarthArXiv'])
            self.assertNotIn('zh',new)
            self.assertEqual(new['added'],'2025-05-30')
    def test_withdrawn(self):
        el='This preprint has been withdrawn.'
        self.assertIsNotNone(ea.detail('73',article()+f'<blockquote>{el}</blockquote>')[0])
        row,notices=ea.detail('73',article()+f'<p class="preprint-text">{el}</p>')
        self.assertIsNone(row)
        self.assertIn('10.31223/x5abc',notices)
    def test_topic_map(self):
        raw=f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{ea.link(73)}</loc><lastmod>2025-08-05</lastmod></url></urlset>'
        refs=ea.sitemap(raw)
        self.assertEqual(refs,{'73':'2025-08-05'})
        queue={}
        ea.combine(queue,{'73':'2025-08-01'},refs,'2025-08-02')
        self.assertEqual(queue,refs)
        ea.combine(queue,{},dict(refs,**{'42':'2024-01-01'}),'2025-08-02')
        self.assertNotIn('42',queue)
    @patch('earth_archive.time.sleep',return_value=None)
    def test_queue_rotates_and_recovers(self,_):
        def fetch(url,**kwargs):
            if url==ea.FEED:return rss(72,73,74)
            if url==ea.link(74):raise TimeoutError
            return article(url.split('/')[-2])
        with patch('earth_archive.get',side_effect=fetch):
            first=ea.monitor(Probe('eadirect'),{},False,1)
            self.assertEqual(first['retry'],{'74':1})
            second=ea.monitor(Probe('eadirect'),first,False,2)
            self.assertEqual(set(second['seen']),{'72','73'})
            self.assertEqual(set(second['pending']),{'74'})
        with patch('earth_archive.get',side_effect=[rss(74),article('74')]):
            third=ea.monitor(Probe('eadirect'),second,False)
            self.assertEqual(third['pending'],{})
            self.assertEqual(third['retry'],{})
            self.assertEqual(len(third['seen']),3)
    @patch('earth_archive.time.sleep',return_value=None)
    def test_throttled(self,_):
        with patch('earth_archive.get',side_effect=[rss(72,73),ea.RateLimited()]) as req:
            state=ea.monitor(Probe('eadirect'),{},False)
            self.assertEqual(req.call_count,2)
            self.assertEqual(len(state['pending']),2)
            self.assertEqual(state['retry'],{})

if __name__=='__main__':unittest.main()
