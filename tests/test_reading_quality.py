"""Regression cases from real source titles, with isolated local update replays."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
from fetch import DATA, CONFIG, read, write, pack
from catalogue import jsonlines
from associate import Index
import notes
import reading_guard as guard
import note_delta as delta
import deepseek_notes as reader
import origin

HOKKAIDO = 'Transient crustal deformation synchronised with the 2025-2026 seismic swarm in Northern Hokkaido, Japan'
TITLE = '日本北海道北部 2025—2026 年震群同期的瞬态地壳形变'
WRONG = '日本千岛群岛北部 2025—2026 年震群同期的瞬态地壳形变'
ROW = dict(id='10.1234/example', title=HOKKAIDO, date='2026-12-30', events=[], proof=[])
ZH = '研究利用地表位移观测分析北海道北部震群期间的地壳形变，讨论断层滑动对观测的贡献。'
EN = 'Surface displacement measurements constrain possible fault slip during the seismic swarm in northern Hokkaido.'


class Screening(unittest.TestCase):
    def test_another_sweep_preserves_place_names_before_swarm(self):
        title='Stress distribution and seismicity patterns of the 2011 seismic swarm in the Messinia basin'
        for raw,expected in [('盆地地震群','盆地震群'),('盆地震群','盆地震群'),('本地震群','本地震群'),('希腊地震群','希腊震群')]:
            normal=notes.typeset(raw,title)
            self.assertEqual(normal,expected)
            self.assertEqual(notes.typeset(normal,title),expected)

    def test_places_sources_and_comparisons(self):
        self.assertTrue(guard.title_problem(HOKKAIDO, WRONG))
        self.assertFalse(guard.title_problem(HOKKAIDO, TITLE))
        self.assertEqual(guard.title_problem(HOKKAIDO, '日本 2025—2026 年震群期间的瞬态地壳形变', strict=True),'missing-place')
        self.assertEqual(guard.title_problem('The Kaikoura earthquake', '新西兰凯库拉地震'), '')
        self.assertFalse(guard.title_problem('Seismic earthflows near Eastern Iburi','北海道胆振东部地震土流'))
        self.assertFalse(guard.title_problem('Stress drops beneath H okkaido', '北海道下方地震应力降'))
        self.assertTrue(guard.title_problem('Tsunami from the Kuril Islands', '库页岛地震海啸'))
        self.assertTrue(guard.title_problem('Crustal structure of Wudalianchi','乌拉尔火山区地壳结构'))
        self.assertTrue(guard.title_problem('The 2026 Baqing earthquake','2026 年会宁地震', strict=True))
        self.assertTrue(guard.guide_problem(HOKKAIDO, '分析千岛群岛北部的震群。', EN))
        self.assertFalse(guard.guide_problem(HOKKAIDO, '与千岛群岛北部的震群对比。', EN, 'A comparison with the Kuril Islands.'))
        self.assertFalse(guard.guide_problem('The Tohoku earthquake','用北海道观测站记录分析海啸。','Comparison at a station.'))
        self.assertFalse(guard.guide_problem('The Kuril Basin','研究萨哈林岛东部沿海的暴露情况。','Landslide tsunami.'))

    def test_no_false_approval_or_loss_of_valid_field(self):
        bad=dict(ROW, translation=WRONG, zh=ZH, en=EN, model=reader.LABEL)
        stats=guard.audit_snapshot(({'k':bad},),{})
        self.assertEqual(stats, dict(checked=1,hiddenTitles=1,hiddenGuides=0))
        self.assertEqual((bad['title'],bad['zh'],bad['id']),(HOKKAIDO,ZH,ROW['id']))
        self.assertNotIn('translation',bad)
        bad.update(translation=TITLE,zh='分析千岛群岛北部的震群。')
        self.assertTrue(guard.screen(bad))
        self.assertNotIn('en',bad)
        self.assertNotIn('zh',bad)
        self.assertEqual(bad['translation'],TITLE)
        bad.update(translation=WRONG)
        approved=dict(translation=WRONG,sourceRevision=0,sourceTitle=HOKKAIDO)
        self.assertFalse(guard.screen(bad,approved))
        self.assertFalse(guard.screen(dict(bad,publisherTitle=True,revision=2)))
        self.assertTrue(guard.screen(dict(bad,revision=2),approved))
        self.assertFalse(guard.screen(dict(bad,model='整理')))
        self.assertTrue(guard.screen(bad))
        self.assertNotIn('model',bad)

    def test_sanity_of_translation_cache_and_term_fixes(self):
        self.assertFalse(notes.reusable(dict(translation=WRONG),ROW))
        self.assertIn('北海道北部',notes.glossary(ROW,{}))
        for label in ('Qwen3-4B',reader.LABEL):
            bad=dict(ROW,translation=WRONG,model=label)
            notes.audit_public_note(bad)
            self.assertNotIn('translation',bad)
        self.assertIn('地热系统',notes.typeset('地质热能系统所诱发的地震','Induced seismicity in geothermal systems'))
        self.assertIn('核幔边界',notes.typeset('地球核心-地幔边界的地形变化','Topography of the core-mantle boundary'))
        self.assertIn('2026 年 1 月 2 日',notes.typeset('发生在 1 月 2 日 2026 年的地震'))
        self.assertNotIn('阶梯式幕式',notes.typeset('粗糙断层呈阶梯式幕式滑动'))
        self.assertTrue(guard.title_problem('Seismicity', '地震活动地震活动地震活动'))

    def test_swarm_cannot_inherit_a_single_event_by_matching_year(self):
        events=[e for e in jsonlines(DATA/'events.jsonl') if e['id'] in (3418,3975,3734,1248,3332)]
        ix=Index(events)
        trial=dict(ROW,kind='article',date='2027-01-01')
        self.assertFalse(ix.assign(trial))
        self.assertFalse(ix.assign(dict(trial,id='10.1093/gji/ggag547')))
        # Explicit earthquake attribution and aftershock studies still work.
        self.assertIn(3975,ix.assign(dict(trial,title='The 2005 volcano‐tectonic earthquake swarm in the Andaman Sea: Triggered by the 2004 great Sumatra‐Andaman earthquake')))
        self.assertEqual(set(ix.assign(dict(trial,id='10.5281/zenodo.25774057'))),{1248,3332})
        self.assertIn('10.1093/gji/ggag547',read(CONFIG/'subject-only.json'))

    def test_restatement_is_not_a_reading(self):
        p=dict(ROW,model=reader.LABEL,translation=TITLE,zh=TITLE+'。',en=EN)
        self.assertIn('guide-restatement',guard.screen(p))
        self.assertNotIn('zh',p)
        self.assertEqual(p['translation'],TITLE)
        self.assertEqual(guard.restates(HOKKAIDO,TITLE,ZH,HOKKAIDO+'.'),'en')
        self.assertEqual(guard.restates('Plate motion','印度板块活动形变','印度板块活动变形。',EN),'zh')
        self.assertFalse(guard.restates(HOKKAIDO,TITLE,ZH,EN))
        with self.assertRaises(ValueError):
            delta.check_row(ROW,dict(p,zh=ZH,en=HOKKAIDO+'.'))

    def test_projection_preserves_useful_chinese_when_english_just_repeats_title(self):
        p=dict(ROW,model=reader.LABEL,translation=TITLE,zh=ZH,en=HOKKAIDO+'.')
        manual=dict(p,model='整理')
        self.assertEqual(guard.project_notes([p,manual]),1)
        self.assertEqual(p['zh'],ZH)
        self.assertNotIn('en',p)
        self.assertIn('en',manual)

    def test_independent_candidate_failure(self):
        bad=dict(ROW)
        self.assertFalse(reader.apply_one(bad,dict(ROW),dict(model=reader.LABEL,translation=WRONG)))
        self.assertEqual(bad,ROW)
        self.assertTrue(reader.apply_one(bad,dict(ROW),dict(model=reader.LABEL,translation=TITLE)))
        self.assertEqual(bad['translation'],TITLE)


class IncrementalChecks(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cwd=Path(tmp.name)
        self.folder=self.cwd/'data'
        self.subject=self.folder/'subjects.jsonl'
        self.status=self.folder/'status.json'
        self.event=dict(ROW,id='10.2345/second',events=[17],proof=['震例核对'])
        name=hashlib.sha256(self.event['id'].encode()).hexdigest()[0]
        self.shard=self.folder/'works'/(name+'.jsonl')
        self.paths=[str(p.relative_to(self.cwd))for p in (self.subject,self.status,self.shard)]
        self.untouched=dict(ROW,id='10.9999/untouched',authors=['Research team'])
        write(self.subject,pack(ROW)+'\n'+pack(self.untouched))
        write(self.shard,pack(self.event))
        self.old=dict(at='2026-12-31T23:59:00Z',offset=42)
        write(self.status,self.old)
        for args in [['init','-q'],['add','data'],['-c','user.name=Test','-c','user.email=reader@example.org','-c','commit.gpgsign=false','commit','-qm','Base']]:
            subprocess.run(['git',*args],cwd=self.cwd,check=True)
        self.ai=dict(at='2027-01-01T00:05:00Z',engine=reader.LABEL,completed=2,attempted=3,state='ok')
        write(self.status,dict(self.old,ai=self.ai))
        self.rows={p['id']:dict(p,model=reader.LABEL,translation=TITLE) for p in (ROW,self.event)}
        self.linked={self.event['id']}
        delta.commit(self.rows,self.linked,self.folder)

    def verify(self):
        delta.verify(self.cwd,'HEAD',self.paths)

    def test_independent_comparison_and_immutable_metadata(self):
        self.verify()
        before=list(jsonlines(self.subject))
        self.assertEqual(before[-1],self.untouched)
        for changes in (dict(id='10.9999/nope'),dict(events=[19]),dict(date='2027-01-01'),dict(title='New title'),
                        dict(authors=['Another author']),dict(translation=WRONG),dict(zh=ZH),dict(model='unknown'),
                        dict(en=EN,zh='错误。'),dict(translation='消息 https://example.org/')):
            with self.subTest(keys=changes.keys()):
                write(self.subject,pack(dict(before[0],**changes))+'\n'+pack(self.untouched))
                with self.assertRaises(ValueError):self.verify()

    def test_no_cross_batch_or_accounting_changes(self):
        for wrong in (dict(completed=1),dict(attempted=1),dict(completed=True),dict(at='free text'),dict(note='extra')):
            write(self.status,dict(self.old,ai={**self.ai,**wrong}))
            with self.assertRaises(ValueError):self.verify()
        write(self.status,dict(self.old,offset=43,ai=self.ai))
        with self.assertRaises(ValueError):self.verify()
        with self.assertRaises(ValueError):delta.verify(self.cwd,'HEAD',['tools/notes.py'])

    def test_deletion_and_overwriting_prohibited(self):
        write(self.subject,pack(self.rows[ROW['id']]))
        with self.assertRaises(ValueError):self.verify()
        p=self.rows[ROW['id']]
        with self.assertRaises(ValueError):delta.check_row(p,dict(p,translation='已发表的标题不可替换'))
        with self.assertRaises(ValueError):delta.check_row(p,dict(p,zh=ZH))
        with self.assertRaises(ValueError):
            delta.check_row(dict(p,events=[1]),dict(p,events=[True],zh=ZH,en=EN))
        self.assertTrue(delta.check_row(p,dict(p,zh=ZH,en=EN)))

    def test_restarts_do_not_spend_again_without_new_material(self):
        from contextlib import nullcontext
        (self.cwd/'deepseek.key').touch()
        write(self.cwd/'reading.json',{'enabled':True})
        write(self.cwd/'reading-check.json',{'checked':self.ai['at']})
        with patch.object(origin,'now',return_value=origin.asdate('2027-01-01T00:06:00Z')), \
             patch.object(origin,'checkout',side_effect=lambda h:nullcontext((self.cwd,'HEAD'))), \
             patch.object(origin,'helper') as helper,patch.object(origin,'changes',return_value=[]):
            self.assertTrue(origin.publish_readings(self.cwd))
            helper.assert_not_called()
            write(self.status,self.old)
            self.assertTrue(origin.publish_readings(self.cwd))
            self.assertIn('--cache-only',helper.call_args.args)
            write(self.status,dict(self.old,at='2027-01-01T00:05:59Z'))
            self.assertTrue(origin.publish_readings(self.cwd))
            self.assertNotIn('--cache-only',helper.call_args.args)

    def test_reader_does_not_rebuild_and_refuses_inconsistent_changes(self):
        (self.cwd/'deepseek.key').touch()
        write(self.cwd/'reading.json',{'enabled':True})
        from contextlib import nullcontext
        with patch.object(origin,'checkout',return_value=nullcontext((self.cwd,'HEAD'))), \
             patch.object(origin,'helper') as helper,patch.object(origin,'send',return_value=True) as send, \
             patch.object(origin,'changes',side_effect=[self.paths,self.paths+['data/works/0.jsonl']]):
            with self.assertRaises(ValueError):origin.publish_readings(self.cwd)
            send.assert_not_called()
            self.assertEqual([c.args[1] for c in helper.call_args_list],['deepseek_notes.py'])
