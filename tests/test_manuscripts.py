"""Subject-only manuscripts, provenance, alternative versions and agency receipts."""
from pathlib import Path
import sys, unittest, tempfile
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import manuscripts as ms,serials,warehouse_archive as wh,update,library

STAMP='2026-12-30T07:00:00Z'
def pre(**extra):
    p=dict(id='10.5194/egusphere-2025-202',kind='preprint',journal='EGUsphere',sources=['Crossref'],
           title='Finite fault inversion and back projection of earthquake rupture using strong motion records',
           basis='posted',authors=['Geo Researcher'],date='2025-09-10',abstractAvailable=True)
    return {**p,**extra}

def report(**extra):
    return {**pre(id='10.3133/ofr20101048',kind='report',sources=[ms.USGS],journal='Open-File Report',
                 mirror='https://pubs.usgs.gov/publication/ofr20101048',basis='published'),**extra}

class Intake(unittest.TestCase):
    def test_server_and_content_required(self):
        for p in [pre(),pre(id='10.1002/essoar.10503652.1',journal='ESS Open Archive'),
                  pre(id='10.31223/osf.io/rzvn2',journal='EarthArXiv'),pre(id='10.48550/arxiv.2502.10004',journal='arXiv',sources=['DataCite']),
                  pre(id='10.21203/rs.3.rs-1234/v1',journal='Research Square'),pre(id='10.5194/sed-4-95-2012',journal='Copernicus Discussions'),
                  report(),report(id='10.60825/agsp-ja69',journal='Fisheries and Oceans Canada',sources=['DataCite'],title='Landslide-generated tsunami of August 2025 and its propagation')]:
            self.assertTrue(ms.platform(p),p['id'])
            found=serials.candidate(p)
            self.assertIsNotNone(found,p['id'])
            self.assertEqual(found['events'],[])
            self.assertEqual(found['proof'],[])
        for p in (pre(abstractAvailable=False),pre(authors=[]),pre(journal='EarthArXiv'),pre(sources=['unknown']),
                  pre(id='10.5194/egusphere-2025-1-rc1'),report(mirror='https://example.org/publication/abc'),
                  report(id='10.1038/example'),report(sources=['Crossref'])):
            self.assertFalse(ms.platform(p),p)
    def test_off_topic_is_not_just_a_keyword(self):
        for title in ('Seasonal radon data and earthquake activity','Distribution of fast radio bursts with earthquake statistics',
                'Earthquake damage and exposure to debris flows','Flood dynamics tracked with seismic waves',
                'Post-traumatic symptoms and earthquake risk','Ambient seismicity on Europan analogs',
                'Quantifying the impact of climate change on earthquake insurance','Mussel shells and the tsunami',
                'Tsunami bore-induced forces on structures','Earthquake hazards program decadal science strategy'):
            self.assertFalse(serials.candidate(report(title=title)),title)
        self.assertTrue(serials.candidate(pre(title='Using far-field deep-ocean tsunami observations to test finite-fault models')))
    def test_group_with_published_version_and_recover_from_withdrawal(self):
        pub=pre(id='10.1073/pnas.20212134',kind='article',journal=serials.PNAS,date='2026-03-11',basis='online')
        draft=pre(related=[pub['id']])
        second=pre(id='10.31223/osf.io/abcd2',journal='EarthArXiv',related=[pub['id']])
        old=serials.refresh({},[pub],{},{},STAMP)
        allrows=serials.refresh(old,[draft,second],{},{},STAMP)
        self.assertEqual(len(allrows),3)
        out=library.grouped(allrows)
        self.assertEqual(len(out),1)
        self.assertEqual(out[0]['id'],pub['id'])
        self.assertEqual({v['id'] for v in out[0]['versions']},{draft['id'],second['id']})
        fresh=serials.refresh(allrows,[],{},[pub['id']],STAMP)
        self.assertEqual(len(library.grouped(fresh)),1)
        self.assertEqual(library.grouped(fresh)[0]['kind'],'preprint')
        self.assertFalse(serials.refresh(allrows,[],{pub['id']:pub},{},STAMP))
    def test_matching_does_not_stall_when_another_task_has_no_cursor_progress(self):
        refs=['10.1002/test%03d'%i for i in range(16)]
        p=pre(related=refs)
        group=update.version_candidates({}, {},[p,None,pre(id='10.1038/example')])
        self.assertEqual(list(group),[p['id']])
        probe=update.Probe('cr')
        with patch.object(update.time,'sleep'),patch.object(update,'get',return_value={'message':{'items':[]}})as call:
            update.related_records(group,probe)
            self.assertEqual(probe.version_after,refs[11])
            update.related_records(group,probe,probe.version_after)
            self.assertIn('doi:'+refs[-1],call.call_args.args[1]['filter'])
            call.side_effect=ValueError('unavailable')
            failed=update.Probe('cr')
            update.related_records(group,failed,refs[11])
            self.assertFalse(failed.version_after)
            self.assertTrue(failed.problems)

class Receipt(unittest.TestCase):
    def test_title_overlap_is_counted_once_and_page_gaps_fail(self):
        def page(root,term,year,n,day,offline):
            return dict(total=1,found=1,distinct=['ok1'],selected=[],done=True)
        with tempfile.TemporaryDirectory() as root,patch.object(wh,'TERMS',('earthquake','tsunami')),patch.object(wh,'retrieve',side_effect=page):
            _,s=wh.scan(Path(root),2010,True)
            self.assertEqual((s['matches'],s['unique']),(2,1))
            with self.assertRaises(ValueError):wh.scan(Path(root),2011,True)
        with patch.object(wh,'TERMS',('tsunami',)),patch.object(wh,'retrieve',return_value=dict(total=2,found=1,distinct=['1'],selected=[],done=True)):
            with self.assertRaises(ValueError):wh.scan(None,2026,True)
