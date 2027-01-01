"""Private model integration. All service and metadata calls are local fakes."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import deepseek_notes as reader
import origin


def item(**more):
    row = dict(id='10.1234/obs', kind='article', events=[7], tags=['geodesy'],
               title='Testing the fault planes using geodetic observations',
               journal='Journal', sources=['Crossref'], authors=['Research team'],
               basis='online', date='2026-12-31')
    row.update(more)
    return row


def chat(fields, reason='stop'):
    return {'choices':[{'finish_reason':reason, 'message':{'content':json.dumps(fields)}}],
            'usage':{'prompt_tokens':123, 'completion_tokens':62}}


SOURCE = ('The team analysed satellite displacements near the fault. Comparing two '
          'possible fault planes with the observations constrained the source geometry. '
          'The preferred plane matched the measured vertical deformation.')
ANSWER = {'translation':'通过大地测量观测检验断层面',
          'zh':'研究采用卫星位移观测，对比两个候选断层面的模拟结果。优选断层面能解释测得的垂直形变。',
          'en':'Satellite displacement measurements helped discriminate two fault geometries. The preferred plane reproduced the observed vertical displacement.'}


class ReaderTests(unittest.TestCase):
    def test_title_is_not_an_abstract(self):
        p = item(authors=['Private author'], url='https://example.org/not-relevant')
        fields, body = reader.prepare(p)
        self.assertEqual(fields,['translation'])
        self.assertNotIn('Private author', str(body))
        self.assertNotIn('example.org', str(body))
        self.assertNotIn(p['id'], str(body))
        self.assertEqual(body['response_format']['type'], 'json_object')
        self.assertEqual(body['thinking']['type'],'disabled')
        self.assertFalse(reader.validated(p, fields, chat(ANSWER)))
        t = {'translation':ANSWER['translation']}
        self.assertEqual(reader.validated(p, fields, chat(t))['model'],reader.LABEL)
        self.assertIsNone(reader.prepare(item(translation='已译')))

    def test_filtered_and_truncated_completion(self):
        p = item(_abstract=SOURCE)
        f, _ = reader.prepare(p)
        out = reader.validated(p, f, chat(ANSWER))
        self.assertTrue(out.get('zh') and out.get('en'))
        self.assertFalse(reader.validated(p, f, chat(ANSWER,'length')))
        for text in ('https://unverified.invalid','error\nresponse','<script>', 'bearer token'):
            self.assertFalse(reader.validated(p, f, chat(dict(ANSWER, zh=text))))
        changed = dict(ANSWER, zh='声称使用了 765 个测站并进行了反投影。'+ANSWER['zh'])
        self.assertNotIn('zh',reader.validated(p,f,chat(changed)))
        self.assertFalse(reader.validated(p,f,chat({**ANSWER,'events':[99]})))
        self.assertIsNone(reader.prepare(item(title='Bearer test')))
        self.assertNotIn('contact@example.net',str(reader.prepare(item(_abstract=SOURCE+' contact@example.net'))))

    def test_no_overwrite_no_stale_editions(self):
        p = item(_abstract=SOURCE)
        out = reader.validated(p, reader.prepare(p)[0], chat(ANSWER))
        self.assertFalse(reader.apply_one(item(model='整理'),p,out))
        self.assertFalse(reader.apply_one(item(revision=2),p,out))
        self.assertFalse(reader.apply_one(item(title='Corrected title'),p,out))
        self.assertFalse(reader.apply_one(item(textKey='revised'),p,out))
        target = item(publisherTitle=True, translation='期刊原有题名')
        self.assertTrue(reader.apply_one(target,p,out))
        self.assertEqual(target['translation'],'期刊原有题名')
        self.assertEqual((target['events'],target['date']),([7],'2026-12-31'))
        self.assertFalse(reader.apply_one(target,p,out))

    def test_same_doi_and_title_and_revision_only(self):
        row = item(_abstract=SOURCE)
        load = lambda *a,**k:{'message':{}}
        for impostor in (dict(row,id='10.1234/wrong'),dict(row,title='Same DOI, wrong title'),
                         dict(row,revision=4)):
            with patch('metadata.crossref',return_value=impostor):
                self.assertEqual(reader.recover(item(),load),'')
        with patch('metadata.crossref',return_value=row):
            self.assertEqual(reader.recover(item(),load),SOURCE)
            self.assertEqual(reader.recover(item(revision=2),load),'')
        self.assertEqual(reader.recover(item(),MagicMock(side_effect=reader.RateLimited())) ,'')

    def test_publication_date_wins_over_accession(self):
        today=reader.asdate('2027-01-01T03:30:00Z').date()
        self.assertTrue(reader.recent(item(),{},today))
        self.assertFalse(reader.recent(item(date='2004-12-26', indexedAt='2027-01-01T01:00:00Z'),{},today))
        self.assertFalse(reader.recent(item(date='2027-01-02'),{},today))
        self.assertFalse(reader.recent(item(basis='seen'),{},today))

    def test_priority_across_years_and_trusted_dates(self):
        today = reader.asdate('2027-01-01T03:30:00Z').date()
        cfg = {'backfill': True, 'since': '2026-12-28'}
        self.assertTrue(reader.recent(item(date='2026-12', indexedAt='2026-12-31'), cfg, today))
        self.assertFalse(reader.recent(item(date='2027-02', indexedAt='2027-01-01'), cfg, today))
        self.assertFalse(reader.recent(item(basis='registered', indexedAt='2027-01-01'), cfg, today))
        keys = ['old', 'thismonth', 'new', 'priority', 'historic']
        data = zip(keys, [7,7,8,7,8], ['2005-03-01','2026-12-20','2027-01-01','2026-12-30','2014-02-25'])
        works = {'10.1234/'+k:item(id='10.1234/'+k, title='Fault displacement at '+k, date=d, events=[i])
                 for k,i,d in data}
        order = [p['id'].split('/')[-1] for p in reader.queue(works,cfg,{},today,{7})]
        self.assertEqual(order, ['priority','new','thismonth','old','historic'])
        cfg['backfill'] = False
        self.assertEqual(len(reader.queue(works,cfg,{},today,{7})),3)

    def test_existing_translation_prompts_for_notes_only(self):
        p = item(publisherTitle='已核实译题', _abstract=SOURCE)
        fields, body = reader.prepare(p,'n/a')
        self.assertEqual(fields,['zh','en'])
        self.assertNotIn('translation',str(body))
        self.assertNotIn('n/a',str(body))
        result = reader.validated(p,fields,chat({k:ANSWER[k] for k in fields}))
        self.assertTrue(reader.apply_one(p,dict(p),result))
        self.assertEqual(p['publisherTitle'],'已核实译题')
        self.assertEqual(p['zh'],ANSWER['zh'])
        self.assertNotIn('translation',p)

    def test_budget_is_persistent_and_reserves_on_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            body = reader.prepare(item())[1]
            with patch.object(reader, 'post', return_value=chat({})) as send:
                wallet = reader.Budget(home, 5)
                wallet.run(body)
                self.assertEqual(wallet.row['micro'],123*reader.INPUT_RATE+62*reader.OUTPUT_RATE)
                self.assertEqual(reader.Budget(home,5).row,wallet.row)
                with self.assertRaises(reader.Unavailable):
                    reader.Budget(home,0).run(body)
                with self.assertRaises(reader.Unavailable):
                    wallet.run(dict(body,model='unexpected'))
                self.assertEqual(send.call_count,1)
            with patch.object(reader,'post',side_effect=TimeoutError):
                with self.assertRaises(TimeoutError):
                    wallet.run(body)
            new=reader.Budget(home,5).row
            self.assertGreater(new['micro'],1000)
            self.assertEqual(new['calls'],2)

    def test_interactive_rotation_preserves_working_key_until_verified(self):
        import rotate_key
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp)
            (home/'reading.json').write_text('{}')
            path=home/'deepseek.key'
            path.write_text('existing')
            key='sk-'+'0'*32
            with patch.object(rotate_key,'accepted',return_value=False) as check:
                self.assertFalse(rotate_key.replace(home,''))
                check.assert_not_called()
                self.assertFalse(rotate_key.replace(home,key))
                self.assertEqual(path.read_text(),'existing')
                with patch.object(rotate_key,'accepted',return_value=True):
                    self.assertTrue(rotate_key.replace(home,key))
                    self.assertEqual(reader.secret(home),key)
                    self.assertEqual(path.stat().st_mode & 0o777,0o600)
                    home.chmod(0o755)
                    with self.assertRaises(ValueError):
                        rotate_key.replace(home,key)
                    home.chmod(0o700)

    def test_guarded_home_and_no_redirect(self):
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp)
            self.assertIsNone(reader.safe_policy(home))
            reader.write(home/'reading.json',dict(enabled=True,daily_fen=999,batch=1,backfill=False))
            with self.assertRaises(reader.Unavailable):
                reader.safe_policy(home)
            key=home/'deepseek.key'
            key.write_text('sk-'+'z'*30)
            key.chmod(0o644)
            with self.assertRaises(reader.Unavailable):
                reader.secret(home)
            key.chmod(0o600)
            with patch('http.client.HTTPSConnection') as https:
                conn=https.return_value
                conn.getresponse.return_value.status=302
                with self.assertRaisesRegex(reader.Unavailable,'HTTP 302'):
                    reader.post(home, {})
                self.assertEqual(https.call_args.args[0],'api.deepseek.com')
                self.assertEqual(conn.request.call_args.args[:2],('POST','/chat/completions'))
                self.assertEqual(conn.request.call_count,1)
                conn.close.assert_called_once()

    def test_publishing_permissions(self):
        for path in ('data/works/2.jsonl','data/subjects.jsonl','data/status.json'):
            self.assertTrue(origin.allowed(path,'readings'))
        for path in ('data/events.jsonl','data/leads.jsonl','data/origin.json','config/titles.json',
                     'deepseek.key','data/works/../secret.jsonl','data/reading-sources.json'):
            self.assertFalse(origin.allowed(path,'readings'))
        self.assertFalse(origin.substantive(['data/status.json']))
        with tempfile.TemporaryDirectory() as tmp, patch.object(origin,'checkout') as work:
            self.assertTrue(origin.publish_readings(Path(tmp)))
            work.assert_not_called()


class ResearchSignals(unittest.TestCase):
    def test_only_new_ids_can_expedite_a_real_sweep(self):
        from live_research import reconcile
        state, changes = reconcile({}, {'eartharxiv':{'a','b'}, 'journals':{'x'}}, 't1')
        self.assertFalse(changes)
        again, changes = reconcile(state, {'journals':{'x'}}, 't2')
        self.assertFalse(changes)
        self.assertEqual(again['eartharxiv'],state['eartharxiv'])
        next_state, changes = reconcile(again, {'eartharxiv':{'a','c'}}, 't3')
        self.assertEqual(changes,['eartharxiv'])
        _, changes = reconcile(next_state, {'eartharxiv':{'b','a'}}, 't4')
        self.assertFalse(changes)

    def test_issn_and_doi_and_relevant_title(self):
        import live_research as feed, serials
        self.assertEqual(set(feed.SERIES),{n for _,keys in serials.VENUES.values() for n in keys})
        page={'message':{'items':[
            {'title':['Clinical rehabilitation after injury'],'ISSN':['0027-8424'],'DOI':'10.1234/irrelevant'},
            {'title':['Fault slip following earthquakes'],'ISSN':['0000-0000'],'DOI':'10.1234/other'},
            {'title':['Earthquake observations'],'ISSN':['1944-8007'],'DOI':'bad'},
            {'title':['Tsunami source inversion'],'ISSN':['1385-013X'],'DOI':'10.1234/good'}]}}
        with patch('live_research.get',return_value=page):
            self.assertEqual(feed.top_journals(),{'10.1234/good'})

    def test_single_feed_failure_preserves_last_known_page(self):
        import live_research as feed
        with tempfile.TemporaryDirectory() as tmp, patch.object(feed,'deposits',side_effect=TimeoutError), \
            patch.object(feed,'preprints',return_value={'manuscript'}), patch.object(feed,'top_journals',return_value=set()):
            path=Path(tmp)/'research-feeds.json'
            feed.write(path,{'datacite':{'at':'prior','ids':['10.1234/old']},'eartharxiv':{'ids':['prior']}})
            self.assertEqual(feed.check(Path(tmp)),['eartharxiv'])
            self.assertEqual(feed.read(path)['datacite']['at'],'prior')
