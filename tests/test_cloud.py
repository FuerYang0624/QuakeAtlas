import sys, unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from cloud_plan import choose, record

class CloudPlan(unittest.TestCase):
    def setUp(self):
        self.start=datetime(2026,1,2,6,24,tzinfo=timezone.utc)
        self.state={'at':'2026-01-02T06:24:00Z','added':4,'addedEvents':1}
        self.env={'GITHUB_ACTIONS':'true','GITHUB_EVENT_NAME':'schedule','GITHUB_RUN_ID':'123456'}
        record(self.state,{},self.env)
    def check(self,m,live=None,event='schedule',manual=False,track=False):
        return choose(event,manual,track,self.state,self.start+timedelta(minutes=m),live or (lambda:self.state['at']))
    def test_no_repetition_and_later_recovery(self):
        self.assertEqual(self.check(23),'skip')
        self.assertEqual(self.check(0),'skip')
        self.assertEqual(self.check(44),'skip')
        self.assertEqual(self.check(45),'refresh')
        self.assertEqual(self.check(88),'refresh')
        self.assertEqual(self.check(230),'refresh')
        self.assertEqual(self.check(20,lambda:'old'),'publish')
        def unavailable():raise TimeoutError()
        self.assertEqual(self.check(2,unavailable),'publish')
        self.assertEqual(self.check(77,unavailable),'refresh')
    def test_recent_ingestion_must_not_mask_a_stale_note_or_new_earthquake(self):
        self.state.update(ai={'at':'2026-01-02T06:26:00Z','completed':5},
                          origin=[{'path':'events','at':'2026-01-02T06:25:00Z'}])
        self.assertEqual(self.check(6,lambda:dict(self.state)),'skip')
        self.assertEqual(self.check(6,lambda:dict(self.state,ai={})),'publish')
        self.assertEqual(self.check(6,lambda:dict(self.state,origin=[])),'publish')
        self.assertEqual(self.check(6,lambda:self.state['at']),'publish')
        self.assertEqual(self.check(6,lambda:{}),'publish')

    def test_manual_and_push(self):
        self.assertEqual(self.check(1,event='workflow_dispatch',manual=True),'refresh')
        self.assertEqual(self.check(3,event='workflow_dispatch',track=True),'refresh')
        self.assertEqual(self.check(100,event='push'),'publish')
        self.assertEqual(self.check(1,event='workflow_dispatch'),'publish')
        self.state['runs'][0]['event']='workflow_dispatch'
        self.assertEqual(self.check(26),'refresh')
    def test_history_only_tracks_real_ingestion(self):
        old=self.state.copy()
        for n in range(40):record(self.state,self.state,{**self.env,'GITHUB_RUN_ID':str(500+n)})
        self.assertEqual(len(self.state['runs']),32)
        record(self.state,self.state,{**self.env,'GITHUB_RUN_ID':'539'})
        self.assertEqual(len(self.state['runs']),32)
        self.assertEqual(self.state['runs'][0]['event'],'schedule')
        record(old,old,{})
        self.assertEqual(old['runs'][0]['run'],'123456')
        self.assertEqual(choose('schedule',False,False,{},self.start,None),'refresh')
