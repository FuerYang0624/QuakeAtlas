"""Regression checks for polling and publishing without contacting external services."""
import sys
from pathlib import Path
from contextlib import nullcontext
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import origin
import live_research
import notes
from fetch import asdate,read,write

LAST='2027-01-01T08:52:32Z'
START='2027-01-01T08:50:00Z'
REBOOT='2027-01-01T09:12:56Z'
LATER='2027-01-01T09:26:10Z'


class Schedule(unittest.TestCase):
    def test_reboot_resumes_deadline(self):
        r=origin.remaining
        self.assertEqual(r({'checked':LAST},{'at':LAST},asdate(REBOOT)),origin.Deferred(LAST,576))
        self.assertEqual(r({'checked':LAST,'started':START},{'at':LAST},asdate(REBOOT)),origin.Deferred(LAST,424))
        self.assertIsNone(r({'checked':LAST},{'at':LAST},asdate('2027-01-01T09:22:32Z')))
        self.assertIsNone(r({'checked':LAST},{'at':LAST},asdate(LATER)))
        self.assertIsNone(r({'checked':LATER},{'at':'2027-02-31T12:00:00Z'},asdate(REBOOT)))
        self.assertIsNone(r({'checked':{}},{'at':'invalid'},asdate(REBOOT)))

    def test_newer_success_overrides_old_clock(self):
        r=origin.remaining
        server={'checked':LAST,'started':START}
        self.assertEqual(r(server,{'at':REBOOT},asdate(LATER)).seconds,1006)
        self.assertIsNone(r(server,{'at':REBOOT,'checks':{'usgs':{'status':'ok'},'cr':{'status':'failed'}}},asdate(LATER)))
        self.assertEqual(r(server,{'at':START},asdate(REBOOT)).seconds,424)

    def run_loop(self,result,signal=False):
        stop,request,reader=Mock(),Mock(),Event()
        stop.is_set.side_effect=[False,False,True] if signal else [False,True]
        request.wait.return_value=signal
        with patch.object(origin,'STOP',stop),patch.object(origin,'EXPEDITE',request),\
                patch.object(origin,'READING',reader),patch.object(origin.time,'monotonic',return_value=0),\
                patch.object(origin,'inspect',return_value=result):
            origin.loop(Path('.'),'literature',1800)
        return request,stop,reader

    def test_skipped_check_is_not_a_model_job(self):
        request,stop,reader=self.run_loop(origin.Deferred(LAST,576))
        request.wait.assert_called_once_with(576)
        stop.wait.assert_not_called()
        self.assertFalse(reader.is_set())
        request,stop,reader=self.run_loop(origin.Deferred(LAST,576),True)
        stop.wait.assert_called_once_with(0)
        self.assertFalse(reader.is_set())
        request,stop,reader=self.run_loop(origin.Deferred(LAST,1600),True)
        stop.wait.assert_called_once_with(400)
        self.assertFalse(reader.is_set())
        request,stop,reader=self.run_loop(True)
        request.wait.assert_called_once_with(1800)
        self.assertTrue(reader.is_set())

class Receipts(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name)
        self.cwd=self.home/'test'
        self.status=self.cwd/'data/status.json'
        write(self.status,dict(at=START))
        self.sweep=dict(at=LATER,checks={'cr':dict(status='ok',checked=LATER)},added=0,addedEvents=0)

    def inspect(self):
        def run_once(cwd,tool,*args,**kwargs):
            self.assertEqual(tool,'update.py')
            write(self.status,self.sweep)
        with patch.object(origin,'now',return_value=asdate(LATER)),\
                patch.object(origin,'checkout',return_value=nullcontext((self.cwd,'abc'))),\
                patch.object(origin,'helper',side_effect=run_once),\
                patch.object(origin,'changes',return_value=['data/leads.jsonl','data/status.json']),\
                patch.object(origin,'send',return_value=True) as send:
            self.assertTrue(origin.inspect(self.home,'literature'))
            send.assert_called_once_with(self.cwd,'abc','literature',['data/status.json',origin.PUBLIC_LOG])

    def test_empty_success_publishes_only_receipts(self):
        write(self.home/'events.json',dict(checked=LAST,reachable=['usgs'],digest='private'))
        write(self.home/'research-feeds.json',dict(journals=dict(at=LAST,ids=['private']),datacite=dict(at='bad'),other={'at':LAST}))
        write(self.cwd/origin.PUBLIC_LOG,dict(probes=dict(cenc=START,unknown=START)))
        self.inspect()
        public=read(self.cwd/origin.PUBLIC_LOG)
        self.assertEqual(public['probes'],dict(usgs=LAST,cenc=START,journals=LAST))
        self.assertEqual(public['changes'],[dict(path='literature',at=LATER,entries=0,events=0,sources=['cr'])])
        receipt=read(self.home/'literature.json')
        self.assertTrue(receipt['published'])
        self.assertEqual(receipt['started'],LATER)
        self.assertFalse(receipt['changed'])

    def test_no_fake_success_when_only_bulletins_or_old_records(self):
        self.sweep['checks']={'usgs':dict(status='ok',checked=LATER),
                               'oa':dict(status='ok',checked=LAST),'cr':dict(status='failed',checked=LATER)}
        with self.assertRaisesRegex(ValueError,'No verified scholarly source'):self.inspect()
        self.assertFalse((self.home/'literature.json').exists())
        self.assertFalse((self.cwd/origin.PUBLIC_LOG).exists())

    def test_mismatch_is_not_a_receipt(self):
        self.sweep['added']=2
        with self.assertRaisesRegex(ValueError,'Unexpected additions'):self.inspect()
        self.assertFalse((self.home/'literature.json').exists())

    def test_failed_probe_preserves_actual_last_success(self):
        file=self.home/'research-feeds.json'
        write(file,{'eartharxiv':dict(at=LAST,ids=['old']),'journals':dict(at=LAST,ids=[])})
        with patch.object(live_research,'now',return_value=asdate(LATER)),\
                patch.object(live_research,'preprints',side_effect=TimeoutError),\
                patch.object(live_research,'deposits',return_value=set()),\
                patch.object(live_research,'top_journals',return_value={'new'}):
            self.assertEqual(live_research.check(self.home),['journals'])
        with patch.object(origin,'now',return_value=asdate(LATER)):
            self.assertEqual(origin.public_probes(self.home,{'usgs':'2099-01-01T00:00:00Z'}),
                             dict(eartharxiv=LAST,journals=LATER,datacite=LATER))

class HistoricalTitle(unittest.TestCase):
    def test_date_after_typography_is_valid(self):
        title='Moment Tensor Inversion for the 5 July 1930 Montilla Earthquake (Southern Spain)'
        paper=dict(title=title,translation='5 月 7 日 1930 年蒙蒂拉地震（西班牙南部）',model='Qwen3-4B')
        notes.audit_public_note(paper)
        self.assertIn('1930 年 7 月 5 日',paper['translation'])
        self.assertTrue(notes.translated_title(paper['translation'],title))
        old=paper.copy()
        notes.audit_public_note(paper)
        self.assertEqual(paper,old)
        paper.update(translation='5 月 9 日 1930 年蒙蒂拉地震',zh='分析了矩张量解。',en='The moment tensor was analysed.')
        notes.audit_public_note(paper)
        self.assertNotIn('translation',paper)
        self.assertEqual(paper['en'],'The moment tensor was analysed.')
        self.assertEqual(paper['title'],title)
