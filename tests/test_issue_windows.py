"""Issue enumeration, edition identity, and evidence before attribution."""
from pathlib import Path
import sys,unittest
from unittest.mock import patch
from datetime import date
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import metadata as md,serials,scope_filter as scope,update

def fixture(i,src='S2764997981'):
    return dict(id='https://openalex.org/W'+str(1000000+i),type='article',
        authorships=[{'author':{'display_name':'李四'}}],
        title='2012年高邮地震发震构造与震源机制',publication_date='2013-03-01',
        primary_location=dict(source=dict(type='journal',display_name='North China Earthquake Sciences',
                                        id='https://openalex.org/'+src)))
def window(responses):
    p=update.Probe('domestic')
    with patch.object(update,'get',side_effect=responses),patch.object(update.time,'sleep'):
        update.issue_window(p,md.OA_REGIONAL,'2013-01-01','2013-03-31')
    return p

class JournalIntake(unittest.TestCase):
    def test_calendar(self):
        today=date(2026,12,30)
        self.assertEqual(update.archive_window(0,today),('2000-01-01','2000-03-31'))
        self.assertEqual(update.archive_window(107,today),('2026-10-01','2026-12-30'))
        self.assertEqual(update.archive_window(108,today),update.archive_window(0,today))
        self.assertEqual(update.archive_window(95,today)[1],'2023-12-31')

    def test_multiple_pages_and_incomplete(self):
        page={'meta':{'count':201},'results':[fixture(i) for i in range(200)]}
        last={'meta':{'count':201},'results':[fixture(200)]}
        p=window([page,last])
        self.assertEqual((p.total,p.calls,p.problems),(201,2,[]))
        for wrong in [{**last,'results':[fixture(0)]},{**last,'results':[]},
                      {**last,'meta':{'count':202}},{**last,'results':[fixture(201,'unexpected')]},
                      {**last,'results':[dict(fixture(201),publication_date='2024-01-01')]}]:
            p=window([page,wrong])
            self.assertEqual(p.status()['status'],'partial')
            self.assertNotIn('success',p.status())

    def test_regional_works_without_doi(self):
        a=md.openalex(fixture(12))
        self.assertEqual(a['url'],'https://openalex.org/W1000012')
        self.assertEqual(serials.tracked(a),'1003-1375')
        self.assertFalse(serials.tracked({**a,'url':'https://example.com/W1000012'}))
        self.assertIsNone(md.openalex(fixture(12,'S99999999')))
        no=md.openalex(fixture(13,'S7407062039'))
        self.assertEqual(no['journal'],'Science of Tsunami Hazards')
        self.assertEqual(serials.tracked(no),'8755-6839')
        # If the article later has a DOI, it supersedes the no-DOI record.
        with_doi=md.openalex(dict(fixture(12),doi='10.5555/example'))
        first=list(md.Families({r['id']:r for r in [a,with_doi]}).groups())
        self.assertEqual(len(first),1)
        self.assertEqual(first[0][0]['id'],'10.5555/example')

    def test_summary_is_title_text_not_an_abstract_header(self):
        title='Summary of the BA18 Ground-Motion Model for Fourier Amplitude Spectra'
        a=md.openalex(dict(fixture(13),title=title))
        self.assertEqual(a['title'],title)
        a=md.crossref(dict(DOI='10.5555/anew',type='journal-article',title=[title],
            published={'date-parts':[[2021]]},**{'container-title':['Seismological Research Letters']}))
        self.assertEqual(a['title'],title)
        self.assertEqual(md.text('Summary. Seismic waves'),'Seismic waves')
        self.assertEqual(md.text('摘要：地震波'), '地震波')

    def test_earth_observations_vs_endpoints(self):
        for title in ('A real-time seismic damage prediction framework for earthquake early warning',
                      'Population exposure to earthquakes in China',
                      'Numerical study of tsunami bore impact on an elastic emerged plate',
                      'Tsunami disaster education after the 2011 Tohoku earthquake',
                      'Seismic performance of high-rise buildings during the 2025 Myanmar earthquake'):
            self.assertTrue(scope.reason({'title':title,'journal':'Earthquake Spectra','kind':'article'}),title)
        for title in ('2014 Yutian MS7.3 earthquake: structural response of the Bayankala tectonic-block to earthquakes',
                      'Observed intensity and structural damage during the 2024 Panama earthquake',
                      'Stochastic finite fault simulation of 2023 Turkey earthquakes and its application to regional buildings damage estimation',
                      'Earthquake rupture velocity and strong ground motion records from the earthquake sequence'):
            self.assertFalse(scope.reason({'title':title,'journal':'Earthquake Spectra','kind':'article'}),title)
