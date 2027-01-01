"""Regression checks for multi-event papers, exact rows and contextual examples."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import associate
import serials
from fetch import CONFIG, DATA, read
from catalogue import jsonlines
from verify_megathrust import identify, verify, STUDIES


class EvidenceTests(unittest.TestCase):
    def test_origins_must_be_unique_in_space_time_and_magnitude(self):
        origin = dict(id='one', t='2003-05-01T00:00:47Z', lat=-10.0, lon=179.9, m=7.41)
        observed = ('2003-05-01T00:00:00Z', -10., 179.96, 7.55)
        for bad in [dict(t='2003-05-01T00:07:01Z'), dict(lat=20), dict(m=6.)]:
            other = {**origin, **bad, 'id':'other'}
            self.assertEqual(identify([origin, other], *observed), 'one')
            with self.assertRaises(ValueError):
                identify([other], *observed)
        with self.assertRaises(ValueError):
            identify([origin, dict(origin, id='ambiguous')], *observed)

    def test_two_papers_same_table_original_numbering(self):
        roles = read(CONFIG/'readings.json')[STUDIES[0]]['roles']
        verify(roles)
        self.assertEqual(len(roles), 69)
        self.assertEqual(roles['official20010623203314130_33'], '补充表 S1 · 样本 4')
        self.assertEqual(sum('S1' in v for v in roles.values()), 15)
        self.assertEqual(len(set(roles.values())), len(roles))
        self.assertIn('补充表 S2 · 样本 96', roles.values())

    def test_secondary_evidence_and_exclusions(self):
        entries = {e['id']:e for e in jsonlines(DATA/'events.jsonl')}
        usgs = {i:e['solutions']['usgs'] for i,e in entries.items() if 'usgs' in e['solutions']}
        links = read(CONFIG/'associations.json')
        samples = set(links['10.1016/j.epsl.2017.04.003'])
        self.assertEqual(len(samples),50)
        self.assertNotIn(usgs[3975]['id'], samples)
        self.assertEqual(len([u for u in usgs.values() if u['id'] in samples and
                              u['t']<'2010' and u['m']>=7.5 and u['z']<=300]), 50)
        coda = links['10.1029/2019jb018709']
        self.assertIn(usgs[4303]['id'],coda)
        self.assertNotIn(usgs[4304]['id'],coda)
        self.assertEqual(links['10.1038/nature01903'],[usgs[i]['id'] for i in (3830,3831)])

    def test_isc_multi_event_dates_need_a_complete_named_study(self):
        import copy
        from catalogue import Pool
        import discover
        key = '10.1234/example-cape'
        all_events = {e['id']:e for e in jsonlines(DATA/'events.jsonl')}
        sample = [all_events[i] for i in (4324,4100,4325)]
        self.assertEqual([e['t'][:10]for e in sample], ['2003-07-29','2007-02-12','2009-12-17'])
        records = [dict(e['isc'],dois=[key]) for e in sample]
        p = dict(id=key, journal='Tectonophysics', sources=['ISC'], kind='article', date='2013-01',
                 events=[4100], proof=['ISC 书目 · 日期'],
                 title='The earthquakes of 29 July 2003, 12 February 2007, and 17 December 2009 in the region of Cape Saint Vincent')
        def run(paper=p,rows=records):
            events = copy.deepcopy(sample)
            kept = [events[1]]
            waiting = [events[0],events[2]]
            for e in waiting:
                for field in ['id','discovered','isc']:
                    e.pop(field,None)
            out={key:copy.deepcopy(paper)}
            pool=Pool(events)
            count=discover.complete_sequences(pool, kept, waiting, out, rows)
            self.assertEqual(len(kept),1+count)
            self.assertEqual(len(discover.persist(waiting)),2-count)
            self.assertEqual(discover.complete_sequences(pool, kept, waiting, out, rows),0)
            return count,out[key]
        n,full=run()
        self.assertEqual(n,2)
        self.assertEqual(full['events'],[4101,4100,4102])
        self.assertEqual(run(rows=records[:2])[0],0)
        self.assertEqual(run(rows=records+[records[0]])[0],0)
        self.assertEqual(run(rows=[dict(records[0],lat=-45),*records[1:]])[0],0)
        self.assertEqual(run(dict(p,title=p['title'].replace('29 July','28 July')))[0],0)
        self.assertEqual(run(dict(p,kind='data'))[0],0)
        self.assertEqual(run(dict(p,proof=['标题地名']))[0],0)
        self.assertEqual(run(dict(p,title='A review of '+p['title']))[0],0)

    def test_topics_outside_regular_list_do_not_allow_entire_journal(self):
        doi = '10.21924/cst.11.2.2026.2013'
        row = serials.REVIEWED[doi]
        p = dict(id=doi, title=row['sourceTitle'], journal=row['journal'],
                 date=row['year'], kind='article', abstractAvailable=True)
        self.assertTrue(serials.qualifies(p))
        self.assertFalse(serials.qualifies(dict(p,id='10.2111/another')))
        self.assertFalse(serials.qualifies(dict(p,revision=2)))
        self.assertEqual(associate.Index([]).assign(p), {})

    def test_incidental_examples_are_not_case_studies(self):
        guard = associate.review_example
        ab = 'Landslide tsunamis such as those at Palu in 2018 arrive quickly. This review compares methods.'
        title = 'Modeling landslide tsunamis'
        self.assertTrue(guard(title,ab,'palu'))
        self.assertTrue(guard('滑坡海啸研究综述','例如帕卢海啸，传播时间很短。','帕卢'))
        self.assertFalse(guard(title,ab+' We invert for the Palu source.','palu'))
        self.assertFalse(guard(title, 'We simulated cases such as the 2018 Palu tsunami. This review compares observations.', 'palu'))
        self.assertFalse(guard(title, 'We analyze the 2018 Palu tsunami in this review.', 'palu'))
