"""Regressions for evidence availability, backfill fairness and interrupted jobs."""
from __future__ import annotations
import unittest
from contextlib import ExitStack
from pathlib import Path
import sys,tempfile
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import apply_notes as notes
import supplement

def paper(i,**values):
    return dict(dict(id=f'10.7777/p{i:04}',title=f'Seismic waveform inversion on fault segment {i}',
                     authors=['A. Author'],kind='article',journal='Geophysics',tags=['source'],
                     events=[3],proof=['verified'],date='2025-06-10'),**values)

def keyed(rows):return {p['id']:p for p in rows}

class Backfill(unittest.TestCase):
    def setUp(self):
        ctx=ExitStack()
        self.addCleanup(ctx.close)
        root=Path(ctx.enter_context(tempfile.TemporaryDirectory()))
        for key in ('TODO','DONE'):ctx.enter_context(patch.object(notes,key,root/key))

    def test_fresh_first_recovered_abstract_and_cold_title_fit_one_job(self):
        recent=paper(400,kind='preprint')
        old=paper(12,zh='原有导读。',en='Original guide.')
        warm=[paper(i,translation='题名',_abstract='Relevant source text') for i in range(20,40)]
        idle=paper(45,translation='待补摘要',abstractAvailable=True)
        done=paper(55,translation='完整译题')
        curated=paper(59,model='整理')
        records=keyed([recent,old,idle,done,curated,*warm])
        state={}
        job=notes.stage(records,[recent['id']],state,10)
        self.assertEqual(len(job),10)
        self.assertIs(job[0],recent)
        self.assertIn(old,job[:5])
        self.assertTrue(set(keyed(job))<=state['pending'].keys())
        self.assertFalse(any(p in job for p in (idle,done,curated)))
        self.assertEqual(notes.stage(records,[recent['id']],state,1),[recent])
        self.assertEqual(notes.stage(records,[],state,0),[])
        self.assertFalse(notes.TODO.exists())

    def test_regular_run_skips_historical_model_and_abstract_jobs(self):
        from datetime import timedelta
        day=notes.now().astimezone(notes.BJ).date()
        since=(day-timedelta(days=29)).isoformat()
        recent=paper(11,kind='preprint',date=day.isoformat(),basis='posted')
        edge=paper(12,date=since,basis='online')
        old=paper(13,date=(day-timedelta(days=30)).isoformat(),basis='online')
        import_only=paper(14,date=day.isoformat(),basis='registered')
        artifact=paper(15,date=day.isoformat(),kind='data')
        blocked=keyed([old,import_only,artifact])
        self.assertFalse(notes.stage(blocked,list(blocked),{},10,recent_only=True))
        self.assertFalse(notes.TODO.exists())
        rows=blocked|keyed([edge,recent])
        self.assertEqual(notes.stage(rows,[recent['id']],{},10,recent_only=True),[recent,edge])
        known=keyed([edge,old])
        batch,_=supplement.plan(known,known,{'pending':{old['id']:1}},[],since=since)
        self.assertEqual(batch,[edge['id']])

    def test_only_known_abstracts_do_not_trigger_title_based_summaries(self):
        idle=paper(1,translation='已有译题',abstractAvailable=True)
        self.assertEqual(notes.stage(keyed([idle]),[],{},10),[])
        old=paper(2)
        self.assertEqual(notes.stage(keyed([old]),[],{},10),[old])

    def test_validation_attempts_and_stale_revisions(self):
        p=paper(22,title='Earthquake measurements from GPS')
        k=p['id']
        target=keyed([p.copy()])
        state=dict(pending={k:2})
        out={notes.note_key(p):{'translation':'利用GPS观测地震'}}
        notes.integrate(target,state,[dict(p,revision=2)],out)
        self.assertEqual(state['ai']['attempted'],0)
        self.assertEqual(state['pending'][k],2)
        notes.integrate(target,state,[p],out)
        self.assertFalse(state['pending'])
        self.assertNotIn(k,state.get('cooldown',{}))
        self.assertIn('GPS',target[k]['translation'])
        # A partial success moves forward, it does not use a failure slot.
        target=keyed([dict(p,abstractAvailable=True)])
        state=dict(pending={k:2})
        notes.integrate(target,state,[p],out)
        self.assertEqual(state['pending'][k],0)
        for _ in range(3):notes.integrate(target,state,[p],{notes.note_key(p):{}})
        self.assertIn(k,state['cooldown'])
        self.assertEqual(notes.stage(keyed([p]),[],state,10),[])

    def test_batch_stays_bounded_and_recovers_missing_old_abstracts_in_turn(self):
        old=[paper(i)for i in range(40)]
        warm=[paper(i,abstractAvailable=True,translation='已译')for i in range(100,145)]
        fresh=[paper(i)for i in range(201,280)]
        revisit=[p['id']for p in (paper(i)for i in range(401,421))]
        frozen=paper(808,abstractAvailable=True)
        complete=paper(809,zh='已有导读')
        curated=paper(810,model='整理')
        known=keyed([*old,*warm,frozen,complete,curated])
        all_works=known|keyed(fresh)
        state={'pending':dict.fromkeys([*known],0),'cooldown':{frozen['id']:'2999-01-01'}}
        original=state.copy()
        one,c1=supplement.plan(all_works,known,state,revisit)
        self.assertEqual(state,original)
        self.assertEqual(len(set(one)),80)
        self.assertEqual(one[:20],list(keyed(fresh[:20])))
        self.assertTrue(set(revisit)<=set(one))
        self.assertTrue(set(keyed(warm[:16]))<=set(one))
        self.assertTrue(set(keyed(old[:16]))<=set(one))
        self.assertFalse(set(keyed([frozen,complete,curated]))&set(one))
        self.assertEqual(c1['readingAfter'],warm[15]['id'])
        two,c2=supplement.plan(all_works,known,state|c1,revisit)
        self.assertTrue(set(keyed(warm[16:32]))<=set(two))
        three,c3=supplement.plan(all_works,known,state|c2,revisit)
        self.assertEqual(c3['readingAfter'],warm[2]['id'])
        self.assertTrue(set(keyed(warm))<=set(one+two+three))
        self.assertEqual(supplement.plan(all_works,known,state,revisit)[0],one)
