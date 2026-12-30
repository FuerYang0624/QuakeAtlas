"""Subject papers, priority harvesting and secondary metadata contracts."""
import sys,unittest,tempfile,gzip,json
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import serials as s, update as up, openaire as oa, audit_serials as audit
from fetch import write,read

STAMP='2026-12-29T00:30:00Z'
def entry(title='Geodetic constraints on megathrust earthquake rupture',**fields):
    return dict(dict(id='10.1073/pnas.20212134',title=title,kind='article',
         journal=s.PNAS,sources=['Crossref'],authors=['W. Example'],
         basis='online',date='2024-10-19'),**fields)

class Literature(unittest.TestCase):
    def test_deposit_is_not_publication_or_event(self):
        p=entry()
        rows=s.refresh({},[p,p],{},[],STAMP)
        self.assertEqual(len(rows),1)
        k=p['id']
        self.assertEqual((rows[k]['events'],rows[k]['proof']),([],[]))
        self.assertEqual((rows[k]['date'],rows[k]['added']),('2024-10-19','2026-12-29'))
        self.assertFalse(s.refresh(rows,[p],{},[k],STAMP))
        self.assertFalse(s.refresh(rows,[p],{k:dict(p,events=[2],proof=['checked'])},[],STAMP))

    def test_revised_deposit_loses_old_text_and_context(self):
        p=entry(translation='旧译题',abstractAvailable=True,terms=['gps'],scopeSignals=['fault','rupture'])
        k=p['id']
        rows=s.refresh({k:p},[entry('Focal mechanisms of shallow earthquakes on transform faults',revision=2)],{},[],STAMP)
        for key in ['translation','abstractAvailable','scopeSignals']:self.assertNotIn(key,rows[k])
        rows=s.refresh(rows,[entry('Mental health after an earthquake',revision=3)],{},[],STAMP)
        self.assertNotIn(k,rows)

    def test_no_scope_leaks(self):
        for title in ['Depression and anxiety among earthquake survivors',
                      'A tsunami of infections in humans','Foreshock bubbles in the solar wind',
                      'Population displacement and migration after the earthquake',
                      'A new record of magnetic fields in lunar rocks']:
            self.assertFalse(s.candidate(entry(title)),title)
        for title in ['Imaging earthquake rupture with teleseismic backprojection',
                      'Stress transfer between adjacent earthquake ruptures',
                      'Geodetic observations of slow slip on a megathrust',
                      'Tsunami waveforms recorded by offshore pressure gauges']:
            self.assertTrue(s.candidate(entry(title)),title)
        self.assertFalse(s.candidate(entry(kind='conference')))
        self.assertFalse(s.candidate(entry(journal='Journal of X')))
        self.assertFalse(s.candidate(entry(title='Moment tensors in deep learning for medical imaging')))

    def test_transfer_requires_exact_edition(self):
        p=entry(translation='大地测量对巨型逆冲断层破裂的约束',abstractAvailable=True)
        k=p['id']
        for change,eligible in [({},True),({'revision':1},False),({'title':'A different article'},False),({'events':[]},False)]:
            new=dict(entry(),events=[4],proof=['checked'])
            new.update(change)
            s.transfer({k:p},{k:new})
            self.assertEqual(eligible,'translation' in new)
            self.assertEqual(eligible,'abstractAvailable' in new)

    def test_oa_edition_guard(self):
        p=entry()
        k=p['id']
        text='A detailed analysis of earthquake rupture and fault slip using high rate GNSS, waveforms, tsunami data and related measurements reveals evidence of multiple asperities.'
        rec={'pid':[{'@classid':'doi','$':k}],'title':{'$':p['title']},'description':{'$':text}}
        data={'response':{'header':{'total':{'$':1}},'results':{'result':{'metadata':{'oaf:entity':{'oaf:result':rec}}}}}}
        self.assertEqual(oa.descriptions(data,{k:p}),{k:text})
        self.assertFalse(oa.descriptions(data,{k:entry('Other title')}))
        rec['pid'].append({'@classid':'doi','$':'10.1234/different'})
        self.assertFalse(oa.descriptions(data,{k:p}))
        data['response']['results']={}
        with self.assertRaises(ValueError):oa.descriptions(data,{k:p})

class Collection(unittest.TestCase):
    def test_subject_monitoring_is_independent_of_priority_totals(self):
        for journal in ('Geophysical Journal International','Seismica','Earthquake Science','Scientific Reports',
                        'Journal of Geophysical Research: Solid Earth','Journal of Geodesy','Nature Geoscience',
                        'Chinese Journal of Geophysics','Bulletin of the Seismological Society of America'):
            p=entry('Seismic waveform analysis and megathrust earthquake rupture',journal=journal,id='10.1234/study')
            self.assertTrue(s.candidate(p),journal)
            self.assertFalse(s.venue(p))
        self.assertTrue(s.candidate(entry('基于大地测量方法的地震震源反演',journal='地球物理学报')))
        for title in ('Disease surveillance following a megathrust earthquake',
                      'Masonry buildings after earthquakes in California',
                      'Damage to infrastructure after earthquakes',
                      'Solar wind ions in the foreshock of Earth',
                      'Displaced populations and the tsunami','An earthquake in financial markets'):
            self.assertFalse(s.candidate(entry(title,journal='Scientific Reports')),title)

    def test_independent_windows_do_not_skip_an_outage(self):
        p=up.Probe('venues')
        first,second,*_=up.regular_plan(p,True)
        key=up.batch_key(first['filters'])
        old=p.periods[key]
        self.assertIn('since',old)
        with patch('update.cross',side_effect=TimeoutError):
            with self.assertRaises(TimeoutError):up.journal_pass(p,first)
        with patch('update.cross',side_effect=lambda probe,**kw:probe.accept([])):
            up.journal_pass(p,second)
        now=p.status()['periods']
        self.assertNotIn('through',now[key])
        self.assertTrue(now[key]['failed'])
        self.assertFalse(now[up.batch_key(second['filters'])]['failed'])
        self.assertTrue(any(q.get('since') and not q.get('attempted') for q in now.values()))
        q=up.Probe('venues',p.status())
        revisit=up.regular_plan(q)
        self.assertNotEqual(up.batch_key(revisit[0]['filters']),key)
        retry=next(v for v in revisit if up.batch_key(v['filters'])==key)
        self.assertIn('from-created-date:'+old['since'],retry['filters'])
        self.assertNotIn('until-created-date:'+old['until'],retry['filters'])
        # A partial cursor is another failure even when records arrived.
        with patch('update.cross',side_effect=lambda probe,**kw:probe.issue('page limit')):
            up.journal_pass(q,retry)
        self.assertNotIn('through',q.status()['periods'][key])
        # An upstream 429 before ordinary jobs preserves all previous checkpoints.
        self.assertEqual(up.Probe('venues',q.status()).status()['periods'],q.status()['periods'])

    def test_issue_retains_last_good_through(self):
        p=up.Probe('venues',{'priority':{'through':'2021-06-08','checked':'2021-06-09T00:00:00Z'}})
        first,changes=list(up.journal_queries(p,True))[:2]
        self.assertIn('from-created-date:2021-06-07',first['filters'])
        def issue(probe,**kw):
            probe.accept([entry()])
            probe.issue('incomplete page')
        with patch.object(up,'cross',side_effect=issue):up.priority_pass(p,first)
        z=p.status()['priority']
        self.assertEqual((z['status'],z['through']),('partial','2021-06-08'))
        with patch.object(up,'cross',side_effect=lambda probe,**kw:probe.accept([entry(),entry()])):
            up.priority_pass(p,changes)
        self.assertEqual(p.priority['changes']['venues'],{'pnas':1,'epsl':0,'grl':0})
        self.assertEqual(p.priority['status'],'partial')

    def test_partition_by_issn_deduplicates_print_and_online(self):
        def result(url,params,**kwargs):
            own=params['filter'].count('issn:')==2
            row='b' if own and 'issn:0003-0000' in params['filter'] else 'a'
            return {'message':{'total-results':1 if own else 2,'items':[{'DOI':'10.0000/'+row,'type':'journal-article'}]}}
        sample=('Group',('0001-0000','0002-0000','0003-0000','0004-0000'))
        with patch.dict(audit.VENUES,group=sample),patch('audit_serials.get',side_effect=result),patch('time.sleep'):
            rows,stamp=audit.retrieve('group',2017)
        self.assertEqual({r['DOI']for r in rows},{'10.0000/a','10.0000/b'})
        self.assertEqual(stamp['got'],stamp['total'])
        self.assertEqual(stamp['pages'],4)

    def test_audit_rejects_repeated_doi(self):
        with tempfile.TemporaryDirectory() as name:
            path=Path(name)
            data,marker=audit.paths(path,'grl',2018)
            write(marker,dict(filter=audit.query('grl',2018),got=2,total=2,at=STAMP))
            doc={'DOI':'10.1029/short1','type':'journal-article'}
            data.write_bytes(gzip.compress(json.dumps([doc,doc]).encode()))
            with self.assertRaises(ValueError):audit.inspect(path,'grl',2018)
            data.write_bytes(gzip.compress(json.dumps([doc,dict(doc,DOI='10.1029/short2')]).encode()))
            self.assertEqual(len(audit.inspect(path,'grl',2018)[0]),2)
