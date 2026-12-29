"""USGS Publication Warehouse ingestion, origin checks and public-field limits."""
import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from library import public
from update import Probe
import usgs_works as source

def example(**items):
    row=dict(indexId='70234001',publicationStatus='PW',doi='10.1785/EXAMPLE',
             title='Coseismic rupture of the 2023 earthquake in Türkiye',
             publicationSubtype={'text':'Journal Article'},seriesTitle={'text':'Test Journal'},
             publicationDate='2025-01-13',publicationYear='2026',displayToPublicDate='2025-10-01T10:14:11',
             docAbstract='<p>A seismic experiment in the epicentral region. </p>'*4,
             contributors={'authors':[dict(family='Wilson',given='Alex',middleInitial='B.',text='PRIVATE'),
                dict(corporation=True,text='PRIVATE'),dict(family='contact'+chr(64)+'test.name')]})
    return {**row,**items}

class Publication(unittest.TestCase):
    def published(self,**kw):
        return source.warehouse(example(**kw),'2025-12-29')
    def test_citation_only(self):
        p=self.published()
        self.assertEqual(p['authors'],['Alex B. Wilson'])
        self.assertNotIn('PRIVATE',str(p))
        self.assertIn('_abstract',p)
        self.assertNotIn('_abstract',public(p))
        self.assertEqual((p['kind'],p['date'],p['id']),('article','2025-01-13','10.1785/example'))
        self.assertEqual(p['mirror'],'https://pubs.usgs.gov/publication/70234001')
        self.assertIsNone(self.published(publicationDate=None))
        self.assertIsNone(self.published(displayToPublicDate='2026-01-01'))
        older=self.published(publicationDate=None,publicationYear='2022')
        self.assertEqual(older['date'],'2022')
    def test_unsupported(self):
        for c in (dict(publicationStatus='Not Public'),dict(doi='x'),dict(indexId='a/../b'),
                  dict(publicationSubtype={'text':'Book Chapter'}),dict(title='Retracted: Earthquake observations'),
                  dict(publicationSubtype={'text':'USGS Numbered Series'})):
            self.assertIsNone(self.published(**c),c)
        p=self.published(publicationSubtype={'text':'USGS Numbered Series'},doi='10.3133/OF12345')
        self.assertEqual(p['kind'],'report')
    def test_non_journal_items(self):
        for venue in ('GSA Special Papers','Special Paper of the Geological Society of America',
                      'Geological Society of America Special Papers','Field Guides'):
            self.assertIsNone(self.published(seriesTitle={'text':venue}))
        self.assertIsNone(self.published(doi='10.1130/2015.2509(03)'))
        self.assertIsNone(self.published(title='Proceedings of a workshop on earthquakes'))
        self.assertIsNotNone(self.published(doi='10.1130/g51515.1'))
    def test_partial_response(self):
        for body in [dict(pageNumber=2,records=[],recordCount=2),dict(pageNumber=1,records=[],recordCount=2),{}]:
            with patch('usgs_works.get',return_value=body):
                with self.assertRaises(ValueError):source.page({},1,100)
    def test_overlap(self):
        p=Probe('warehouse')
        with patch('usgs_works.page',return_value=([example()],1))as page,patch('usgs_works.time.sleep'):
            source.monitor(p)
            self.assertEqual(page.call_count,2)
            self.assertIn('pub_x_days',page.call_args_list[0].args[0])
            self.assertIn('mod_x_days',page.call_args_list[1].args[0])
        self.assertEqual((p.calls,len(p.rows),p.status()['status']),(2,1,'ok'))
