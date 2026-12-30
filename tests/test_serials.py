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
    def test_isprs_annals_alternate_landing_pages(self):
        import metadata as meta
        a,b=[meta.normalize_serial(entry(id='10.5194/'+prefix+'-iii-8-3-2016',
              journal='ISPRS Annals',date='2016-06-07')) for prefix in ('isprsannals','isprs-annals')]
        for p in (a,b):
            self.assertEqual((p['kind'],p['journal']),('conference',meta.ISPRS_ANNALS))
        def groups(x,y):
            return [[p['id'] for p in g] for g in meta.Families({x['id']:x,y['id']:y}).groups()]
        self.assertEqual(groups(a,b),[[b['id'],a['id']]])
        self.assertEqual(groups(b,a),groups(a,b))
        for changed in [dict(authors=[]),dict(authors=['J. Doe']),dict(date='2016-06-09'),
                        dict(title='A different study of the same earthquake')]:
            self.assertEqual(len(groups(a,{**b,**changed})),2)
        self.assertFalse(meta.copernicus_edition('10.5194/isprsannals-iii-8-3-2017'))

    def test_regional_editions_keep_their_identity(self):
        from metadata import serial_identity
        self.assertEqual(serial_identity('Lithosphere','10.24930/1681-9004-2020-20-3-432-448'),'Lithosphere (Russia)')
        self.assertEqual(serial_identity('Lithosphere','10.2113/2024/lithosphere_2024_176'),'Lithosphere')
        self.assertEqual(serial_identity('Journal of Remote Sensing','10.11834/jrs.2020001'),'National Remote Sensing Bulletin')
        self.assertEqual(serial_identity('Journal of Remote Sensing','10.34133/remotesensing.1111'),'Journal of Remote Sensing')

    def test_applied_sciences_keep_physical_earthquake_mechanisms(self):
        for title in ('Seismic inversion of hydrocarbon reservoirs with multichannel records',
                      'Seismic tomography to evaluate reservoir porosity in gas fields',
                      'Seismic characterization of salt domes for mineral exploration'):
            self.assertIsNone(s.candidate(entry(title,journal='Geophysics',id='10.1190/test')),title)
        for title in ('Earthquake focal mechanisms and induced seismicity in a gas field',
                      'Microseismic source location and fault slip around a coal mine'):
            self.assertIsNotNone(s.candidate(entry(title,journal='Geophysics',id='10.1190/test')),title)
        for title,actual in [
                ('Jiban Kogaku Janaru (Japanese Geotechnical Journal)','Japanese Geotechnical Journal'),
                ('Geoscience and Remote Sensing Letters, IEEE','IEEE Geoscience and Remote Sensing Letters'),
                ('Journal of Japan Society of Civil Engineers, Ser. A1 (Structural Engineering ^|^ Earthquake Engineering (SE/EE))',
                'Journal of Japan Society of Civil Engineers, Ser. A1 (Structural Engineering & Earthquake Engineering (SE/EE))')]:
            self.assertEqual(s.serial_title(title),actual)
            self.assertTrue(s.tracked(entry(journal=title,id='10.1000/alias')),title)
        batches=list(up.journal_queries(up.Probe('venues',{}),True))
        priority=','.join('issn:'+i for i in sorted({v for _,keys in s.VENUES.values()for v in keys}))
        self.assertTrue(batches[0]['filters'].startswith(priority+','))
        import catalogue_audit
        archive={i for name,ids in catalogue_audit.registry().values() for i in ids}
        for code in ('1942-2156','2081-9919','0385-1621','1545-598X','0912-7984'):
            self.assertIn(code,archive)
            self.assertEqual(2 if code=='1545-598X' else 0,sum('issn:'+code+',' in v['filters'] for v in batches),code)

    def test_intrusions_differ_from_embankments_and_recovery_studies(self):
        for title,ab in [
                ('Dike intrusion with triggered seismicity in a continental rift',
                 'We used InSAR and relocated earthquakes to infer dike opening and aseismic slip.'),
                ('Slab tearing beneath an island arc',
                 'Receiver functions from an array of seismic stations resolve an offset within the subducting slab.'),
                ('The 2024 Fentale diking episode in a slow extending continental rift',
                 'We use InSAR and seismicity to recover dike opening and normal faulting.')]:
            p=entry(title,journal='Science',**{'_abstract':ab})
            x=s.candidate(p)
            self.assertIsNotNone(x,title)
            self.assertEqual(x['events'],[])
            self.assertTrue(s.qualifies({k:v for k,v in x.items()if k!='_abstract'}))
        for title in ['Performance of earthen dikes under earthquake loads',
                      'Assessing coastal dike damage during an earthquake',
                      'Human health impacts of dike intrusion with triggered seismicity']:
            self.assertFalse(s.candidate(entry(title,journal='Science',
                _abstract='InSAR and seismicity observations show dike opening.')),title)

    def test_residual_observables_keep_source_physics(self):
        for title in ('High-frequency earthquake magnitude for rapid damage assessment',
                'A low-velocity layer atop the mantle transition zone beneath central Asia',
                'Tidal stresses drive seismicity along a major ice shelf rift',
                'Seismic waves could decrease crustal permeability',
                'Do moderate magnitude earthquakes generate seismically induced ground effects?'):
            self.assertTrue(s.candidate(entry(title,journal='Seismological Research Letters')),title)

    def test_checked_translation_no_longer_reenters_the_catalogue(self):
        import metadata
        p={'id':'https://openalex.org/W2368998191','type':'article',
           'primary_location':{'source':{'id':'https://openalex.org/S4306508524','display_name':'Earthquake'}},
           'publication_date':'2012-01-01','title':'An Issue on Coulomb Static Stress Triggering Study:Applied to the 2012 Yushu Earthquake',
           'authorships':[{'author':{'display_name':'Hui Wang'}}]}
        self.assertIsNone(metadata.openalex(p))
        self.assertEqual(metadata.openalex(dict(p,doi='10.1234/example'))['id'],'10.1234/example')
        self.assertEqual(metadata.openalex(dict(p,id='https://openalex.org/W9876543210'))['id'],'oa-w9876543210')

    def test_missing_doi_needs_the_exact_publisher_article(self):
        import metadata as meta
        name='Seismological Research Letters'
        title='The StressTransfer Seismic Network-An Experiment to Monitor Seismically Active Fault Zones'
        url='https://pubs.geoscienceworld.org/ssa/srl/article/92/3/1773/595801/The-StressTransfer-Seismic-Network-An-Experiment'
        src=dict(id='https://openalex.org/S183957208',display_name=name,type='journal')
        item=dict(id='https://openalex.org/W3159279168',type='article',title=title,
                  publication_date='2021-05-01',authorships=[dict(raw_author_name='Sarah Mader')],
                  primary_location=dict(source=src,landing_page_url=url))
        p=meta.openalex(item)
        self.assertEqual(meta.href(p),url)
        self.assertEqual(s.tracked(p),'0895-0695')
        self.assertTrue(s.qualifies(p))
        self.assertFalse(s.tracked(dict(p,journal='Earthquake Science')))
        self.assertIsNone(meta.openalex(dict(item,authorships=[])))
        self.assertIsNone(meta.openalex(dict(item,title='Ground motion from another earthquake')))
        for bad in (url.replace('org/','org.example.net/'),url.replace('srl/','bssa/'),
                    url.replace('595801','..'),url.replace('1773/',''),url+'?x=y'):
            self.assertIsNone(meta.openalex(dict(item,primary_location=dict(source=src,landing_page_url=bad))))
        # Only one row is retained if the DOI appears later.
        later=dict(p,id='10.1785/0220200357',sources=['Crossref'])
        self.assertEqual(len(list(meta.Families({x['id']:x for x in (p,later)}).groups())),1)

    def test_ambiguous_editions_and_publication_type(self):
        import metadata as meta
        label='Geodesy and Cartography'
        self.assertEqual(meta.serial_identity(label,'', ['2029-6991']), label+' (VILNIUS TECH)')
        self.assertEqual(meta.serial_identity(label,'10.22389/0016-7126-2018'),label+' (Russia)')
        self.assertEqual(meta.serial_identity(label,'10.3846/gac.2023.19369',['0016-7126']),label)
        self.assertEqual(meta.serial_identity('Advances in Geosciences'), 'Advances in Geosciences')
        for prefix,press in [('10.5194/adgeo-','Copernicus'),('10.12677/ag.','Hans')]:
            self.assertEqual(meta.serial_identity('Advances in Geosciences',prefix+'1234'),
                             'Advances in Geosciences ('+press+')')
        for label in ('Eos','Temblor',meta.EOS_TRANSACTIONS):
            self.assertEqual(meta.normalize_serial(entry(journal=label))['kind'],'report')
        for prefix in ('isprsarchives','isprs-archives'):
            paper=meta.normalize_serial(entry(id='10.5194/'+prefix+'-xli-a1',journal='ISPRS Archives'))
            self.assertEqual((paper['journal'],paper['kind']),(meta.ISPRS_ARCHIVES,'conference'))
        self.assertEqual(meta.normalize_serial(entry(journal=s.PNAS))['kind'],'article')
        self.assertEqual(meta.normalize_serial(entry(kind='data',journal='Temblor'))['kind'],'data')
        self.assertFalse(s.tracked(entry(kind='conference',journal=meta.ISPRS_ARCHIVES)))
        self.assertTrue(s.tracked(entry(journal='Geodesy and Cartography (VILNIUS TECH)',id='10.3846/gac.2023.19369')))
        for title in ('A report on the 2023 Tsunami Deposit Workshop',
                      'Workshop Preview: Injection-Induced Seismicity Workshop',
                      'Population distributions in tsunami-prone areas'):
            self.assertTrue(s.secondary_noise(entry(title),s.scope.norm(title)))
        self.assertFalse(s.secondary_noise(entry(),s.scope.norm('Postseismic and coseismic deformation from GPS')))
        for title in ('The Curious Case of the Ultradeep 2015 Ogasawara Earthquake',
                      'Are the 2021 and 2010 Haiti earthquakes part of a progressive sequence?'):
            self.assertFalse(s.scope.reason(entry(title,kind='report',journal='Temblor')))
        self.assertTrue(s.scope.reason(entry('Recovery after the Haiti earthquake',kind='report',journal='Temblor')))

    def test_geodesy_and_journal_aliases(self):
        import metadata as meta
        self.assertEqual(meta.serial_title('地震学报:英文版'),'Earthquake Science')
        self.assertIsNone(meta.serial_title('地震学报'))
        self.assertEqual(meta.serial_title('Geoscience and Remote Sensing, IEEE Transactions on'),
                         'IEEE Transactions on Geoscience and Remote Sensing')
        e=entry('Recent developments in seismological geodesy',journal='Geodesy and Geodynamics',id='10.1016/j.geog.2016.04.009')
        self.assertTrue(s.candidate(e))
        for title in ('Rapid revegetation after an earthquake offsets landslide-induced carbon loss',
                      'Scaling of Seismic Ground Motions Generated by Human Crowds',
                      'Tsunami vulnerability and damage models for seismic hazard'):
            self.assertFalse(s.candidate(dict(e,title=title)))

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

    def test_observed_waveforms_geodetic_profiles_and_deep_structures(self):
        for title in ['Seismogeodetic P-wave amplitude and strong determinism',
                      'A generic dependence of earthquakes on the strength profile of the crust',
                      'Full-waveform tomography of Tibet and low velocity zones in the crust',
                      'Compositional structure of the lower mantle from joint seismic tomography',
                      'Inner core rotation captured by earthquake doublets and twin stations',
                      'A seismic attenuation profile of the upper mantle from body waves']:
            self.assertTrue(s.candidate(entry(title)),title)
        for title in ['Profile of Jane Doe','Profile of a seismologist',
                      'Seismic anisotropy in the inner core calculated from cubic iron',
                      'Shear wave anisotropy of textured hcp-Fe in the inner core',
                      'Alloys at the core mantle boundary','Comment on inner core rotation from earthquake doublets',
                      'Full waveform tomography in a lunar crust','A profile of medical risk among earthquake survivors']:
            self.assertFalse(s.candidate(entry(title)),title)

    def test_recovered_observations_do_not_lower_endpoint_requirements(self):
        examples=[
            ('Foreshock-induced slip transients set mainshock nucleation timing','Nature'),
            ('An empirically based steady state friction law and implications for fault stability',s.GRL),
            ('Train Traffic as a Powerful Noise Source for Monitoring Active Faults With Seismic Interferometry',s.GRL),
            ('Imaging the distribution of transient viscosity after the 2016 Mw 7.1 Kumamoto earthquake','Science'),
            ('Seismological evidence for a multifault network at the subduction interface','Nature'),
            ("Multiple seismic reflectors in Earth's lowermost mantle",s.PNAS),
            ('Rayleigh wave attenuation and phase velocity maps from Rayleigh wave dispersion',s.EPSL),
        ]
        for title,journal in examples:
            q=s.candidate(entry(title,journal=journal,abstractAvailable=True,id='10.1000/test'))
            self.assertTrue(q,title)
            self.assertEqual(q['events'],[])
        for title in [
            'Emergency medical services following aftershock sequences',
            'The law and economics of disaster relief following earthquakes',
            'Traffic management after earthquakes and seismic emergency services',
            'Seismic performance assessment of steel moment frames under mainshock-aftershock sequences',
            'Influence of aftershock sequences on collapse capacity of reinforced concrete piers',
            'Single crystal elasticity of the Martian mantle',
            'Study of fault stability for hydrocarbon exploration and recovery',
            'Seismic evidence for mantle melt on Mars']:
            self.assertFalse(s.candidate(entry(title,abstractAvailable=True)),title)
    def test_eartharxiv_omitted_item_rechecked_outside_cursor(self):
        def answer(*ids):
            return dict(message={'total-results':2,'items':[{'DOI':'10.31223/'+v}for v in ids]})
        p=up.Probe('earth')
        with patch.object(up.time,'sleep'),patch.object(up,'get',side_effect=[answer('a'),answer('a','b')])as req:
            up.cross(p,filters='prefix:10.31223',depth=2)
            self.assertEqual(p.status()['status'],'ok')
            self.assertNotIn('cursor',req.call_args_list[-1].args[1])
            self.assertEqual(p.total,2)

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

    def test_graph_requires_matching_title_unique_doi_and_complete_batch(self):
        p=entry()
        key=p['id']
        abstract='We use seismograms and global navigation satellite measurements from a regional array to determine the evolution of earthquake rupture and the spatial distribution of fault slip.'
        rec={'pids':[{'scheme':'doi','value':key}],'mainTitle':p['title'],
             'type':'publication','descriptions':[abstract]}
        data={'header':{'numFound':1,'page':1},'results':[rec]}
        with patch.object(oa,'get',return_value=data) as request:
            self.assertEqual(oa.lookup({key:p}),{key:abstract})
            self.assertEqual(request.call_args[0][1]['filter'],'type:publication,pid:'+key)
        for change in ({'mainTitle':'A revised version'},{'type':'dataset'},
                       {'descriptions':['Retraction '+abstract]},
                       {'pids':rec['pids']+[{'scheme':'doi','value':'10.1234/different'}]},
                       {'pids':[{'scheme':'handle','value':key}]}):
            self.assertFalse(oa.graph_descriptions(dict(data,results=[dict(rec,**change)]),{key:p}))
        with self.assertRaises(ValueError):
            oa.graph_descriptions(dict(data,results=[]),{key:p})
        with self.assertRaises(ValueError):
            oa.lookup({key+'|10.1234/unrequested':p})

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
    def test_compact_notice_query_never_imports_notices_as_studies(self):
        a={'DOI':'10.1000/notice','title':['Withdrawal notice'],
           'update-to':[{'DOI':'10.1000/target','type':'retraction'}]}
        with patch.object(up.time,'sleep'),patch.object(up,'get',return_value={'message':{'items':[a],'total-results':1}})as get:
            p=up.Probe('cr');up.cross(p,filters='from-index-date:2026-01-01,update-type:retraction')
            self.assertEqual(get.call_args.args[1]['select'],'DOI,title,update-to')
            self.assertIn('10.1000/target',p.notices)
            self.assertEqual(p.rows,[])
            self.assertEqual(p.status()['status'],'ok')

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

    def test_verify_large_journal_months_even_on_resume(self):
        def ok(i):
            return {'message':{'total-results':1,'items':[{'DOI':f'10.0000/one{i}','type':'journal-article'}]}}
        with tempfile.TemporaryDirectory() as tmp,patch.object(audit.time,'sleep'),patch.object(audit,'get')as req:
            root=Path(tmp)
            req.side_effect=[ok(1),ok(2),OSError('failed month')]
            self.assertRaises(OSError,audit.partitioned,'reports',2025,12,root)
            req.side_effect=[ok(i)for i in range(3,13)]
            rows,receipt=audit.partitioned('reports',2025,12,root)
            self.assertEqual((len(rows),receipt['months'],req.call_count),(12,12,13))
            self.assertRaises(ValueError,audit.partitioned,'reports',2025,13,root)
            left=root/'parts/reports/2025/1.gz'
            left.write_bytes(left.with_name('2.gz').read_bytes())
            self.assertRaises(ValueError,audit.partitioned,'reports',2025,12,root)

    def test_crossref_partition_union_fails_closed_and_retries_short_page(self):
        def answer(total,*ids):
            return {'message':{'total-results':total,'items':[{'DOI':f'10.0000/{i}','type':'journal-article'}for i in ids]}}
        with patch.object(audit.time,'sleep'),patch.object(audit,'get')as req,patch.object(audit,'PARTITION_AT',2):
            req.side_effect=[answer(3),answer(2,1),answer(2,2),answer(1,3)]+[answer(0)]*10
            rows,receipt=audit.retrieve('reports',2024)
            self.assertEqual(len(rows),3)
            self.assertEqual(req.call_args_list[2].args[1]['order'],'desc')
            req.side_effect=[answer(3),answer(1,1),answer(2,2,1)]+[answer(0)]*10
            self.assertRaises(ValueError,audit.retrieve,'reports',2024)

    def test_no_zero_credit_outside_confirmed_prelaunch(self):
        empty={'message':{'total-results':0,'items':[]}}
        with tempfile.TemporaryDirectory()as tmp,patch.object(audit.time,'sleep'),patch.object(audit,'get')as req:
            req.return_value=empty
            self.assertRaises(ValueError,audit.retrieve,'reports',2011)
            self.assertRaises(ValueError,audit.retrieve,'pnas',2010)
            audit.ensure(Path(tmp),'reports',2010)
            data,report=audit.inspect(Path(tmp),'reports',2010)
            self.assertEqual((data,report['emptyChecks']),([],2))
            report.pop('emptyChecks')
            write(audit.paths(Path(tmp),'reports',2010)[1],report)
            self.assertRaises(ValueError,audit.inspect,Path(tmp),'reports',2010)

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
