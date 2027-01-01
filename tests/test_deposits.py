"""Real failure modes: lost supplementary data, partial cursors, social spillover."""
import json,sys,time,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import deposits as dep,geonet,metadata as md,library,serials,update
from fetch import iso,now

STAMP='2025-11-28T12:00:00Z'
KEY='10.5281/zenodo.17443089'
TITLE='Data and Results for Rupture Dynamics of the 2025 Mw 7.7 Myanmar Earthquake'

def deposit(key=KEY,title=TITLE,typ='Text',**kwargs):
    a=dict(doi=key,state='findable',titles=[{'title':title}],types={'resourceTypeGeneral':typ},
           publisher='Zenodo',creators=[{'name':'Test Author'}],dates=[dict(dateType='Issued',date='2025-11-28')],
           descriptions=[dict(descriptionType='Abstract',description='This repository includes the input files and simulation results for finite-fault models. Write to data@example.test for the description of the data set.')],
           publicationYear=2025,created=STAMP,updated=STAMP)
    a.update(kwargs)
    return dict(id=key,attributes=a)

def page(*rows,total=None,cursor=None):
    return dict(data=list(rows),meta={'total':len(rows) if total is None else total},
                links={'next':'https://api.datacite.org/dois?page%5Bcursor%5D='+cursor} if cursor else {})

class Objects(unittest.TestCase):
    def test_mislabelled_dataset_has_original_type_and_no_raw_abstract(self):
        p=md.datacite(deposit())
        self.assertEqual((p['kind'],p['depositType']),('data','Text'))
        self.assertNotIn('@',p['_abstract'])
        self.assertNotIn('_abstract',library.public(p))
        self.assertTrue(dep.topic(p))
        self.assertFalse(serials.venue(p))
        self.assertNotIn('descriptions',library.public(p))
        self.assertEqual(md.datacite(deposit(publisher={'name':'Zenodo'}))['journal'],'Zenodo')
        for raw in (deposit(typ='JournalArticle'),deposit(publisher='Independent author'),
                    deposit(creators=[]),deposit(descriptions=[]),deposit(state='draft'),
                    deposit(key='10.1234/unverified'),deposit(title='Reports from the 2025 Myanmar Earthquake'),
                    deposit(title='Software and results for a cellular rupture prediction package'),
                    {**deposit(),'id':'10.1234/wrong'}):
            self.assertIsNone(md.datacite(raw))

    def test_no_individual_tensor_or_irrelevant_topic(self):
        for title in ('Replication Data for: Postdisaster Reconstruction and Earthquake Violence',
                      'Dataset of earthquake prediction from social media',
                      'Earthquake ground motion model for human casualties and building damage',
                      'Replication data for annualized losses from tsunamis',
                      'Seismic waveforms and mortality in hospitals after earthquakes'):
            item=md.datacite(deposit(title=title,typ='Dataset'))
            self.assertFalse(item and serials.candidate(item))
        self.assertIsNone(md.datacite(deposit('10.17611/dp/23000386','Moment Tensor for January 01, 2025 MW 5.6 (GCMT) VANUATU ISLANDS','Dataset')))
        self.assertFalse(dep.topic(md.datacite(deposit(typ='Dataset',publisher='Not a verified repository'))))
        self.assertFalse(dep.topic(md.datacite(deposit(typ='Dataset',title='1-Hz PPP displacements at GEONET station 0015 during the 2011 Tohoku Mw9.0 earthquake',publisher='PANGAEA',key='10.1594/pangaea.916228'))))

    def test_structured_creator_and_specific_version_assertion(self):
        title='Satellite deformation data of a recent earthquake (Version 2)'
        prior='10.17603/ds2-aaaa-aaaa'
        desc='This release supersedes Version 1 (doi:'+prior+').'
        obj=deposit('10.17603/ds2-bbbb-bbbb',title,'Dataset',publisher='DesignSafe-CI',
            creators=[{'givenName':'A.','familyName':'Example'}],
            descriptions=[{'descriptionType':'Abstract','description':desc}])
        p=md.datacite(obj)
        self.assertEqual(p['authors'],['A. Example'])
        self.assertIn(prior,p['related'])
        obj['attributes']['descriptions'][0]['description']=desc.replace('supersedes','cites')
        self.assertNotIn('related',md.datacite(obj))

    def test_late_complete_page_uses_same_cutoff_and_keeps_one_copy(self):
        current=iso(now());a=deposit(typ='Dataset',created=current)
        b=deposit('10.5281/zenodo.2211446',typ='Dataset',created=current)
        with patch.object(dep.time,'sleep'),patch('update.get') as get:
            get.side_effect=[page(a,total=2),page(a,b)]
            p=update.Probe('dc')
            update.dc_stream(p)
            self.assertEqual(p.status()['status'],'ok')
            self.assertEqual([r['id']for r in p.rows],[a['id'],b['id']])
            self.assertEqual(get.call_args_list[0],get.call_args_list[1])
            get.side_effect=[page(a,total=2),page(a),page(a)]
            p=update.Probe('dc',{'success':STAMP})
            update.dc_stream(p)
            self.assertEqual(p.status()['status'],'partial')
            self.assertEqual(p.status()['success'],STAMP)
            self.assertEqual(len(p.rows),1)
            get.side_effect=[page(a,a)]
            p=update.Probe('dc')
            update.dc_stream(p)
            self.assertEqual(p.status()['status'],'failed')
            get.side_effect=update.RateLimited('busy')
            with self.assertRaises(update.RateLimited):
                update.dc_stream(update.Probe('dc'))

    def test_early_application_data_do_not_mask_method_papers(self):
        self.assertIsNone(md.datacite(deposit(title='Buildings surveyed after the earthquake',typ='Dataset')))
        self.assertIsNone(md.datacite(deposit(title='SR-GEO-PoC Earthquake prediction model',typ='Report')))
        p=md.datacite(deposit(title='Testing earthquake prediction models with catalogs of induced seismicity',typ='Preprint'))
        self.assertEqual(p['kind'],'preprint')
        for root,holder in [('10.21979/n9/','DR-NTU (Data)'),('10.57760/','Science Data Bank')]:
            p=md.datacite(deposit(root+'data4',publisher=holder,typ='Dataset'))
            self.assertTrue(dep.topic(p))
            self.assertFalse(dep.repository(p['id'],'Unknown archive'))

    def test_figshare_data_not_single_figures(self):
        f=dict(key='10.6084/m9.figshare.12345678.v1',typ='Dataset',publisher='figshare')
        self.assertEqual(md.datacite(deposit(**f))['kind'],'data')
        self.assertFalse(md.datacite(deposit(**f,title='Figure 3: Results from earthquake rupture scenarios')))
        self.assertFalse(md.datacite(deposit(**f,descriptions=[])))
        self.assertFalse(md.datacite(deposit(**f,title='Supplementary material for an earthquake rupture study')))

    def test_topic_versions_keep_both_dois_and_never_merge_an_article(self):
        from build import slim
        one=md.datacite(deposit(typ='Dataset'))
        key='10.5281/zenodo.17443088'
        other=md.datacite(deposit(key=key,typ='Dataset',relatedIdentifiers=[
             dict(relatedIdentifier=KEY,relatedIdentifierType='DOI',relationType='HasVersion')]))
        paper=dict(one,id='10.1029/example',kind='article',journal=serials.GRL,related=[key])
        topics=serials.refresh({},[one,other],{paper['id']:paper},{},STAMP)
        self.assertEqual(set(topics),{KEY,key})
        groups=library.grouped(topics)
        self.assertEqual(len(groups),1)
        summary=slim(groups[0])
        self.assertEqual({summary['id'],*summary['versions']},{key,KEY})
        self.assertEqual(summary['versions'],[v['id'] for v in summary['versionDetails']])
        self.assertFalse(summary['events'])
        self.assertTrue(serials.qualifies(summary))

    def test_missing_geodesy_and_tremor_terms(self):
        entry=lambda s:serials.candidate(dict(title=s,kind='article',id='10.1029/valid',
               authors=['P. Test'],journal=serials.GRL,date='2021',sources=['Crossref']))
        for title in ('Satellite geodetic imaging reveals internal deformation of western Tibet',
                      'Deep learning can predict laboratory quakes from active source seismic data',
                      'Depth-dependent mode of tremor migration beneath Kii Peninsula, Nankai subduction zone',
                      'Meteotsunami observed by the deep-ocean seafloor pressure gauge network'):
            self.assertTrue(entry(title),title)
        for title in ('Thrust faults and the near-surface strength of asteroid 433 Eros',
                      'Normal faults on Ceres: a mechanical interpretation',
                      'Human centered design and seismic network engagement',
                      'Tsunami loss of life and clinical treatment of patients'):
            self.assertFalse(entry(title),title)

    def test_geonet_box_center_and_strict_membership(self):
        obj=deposit(key='10.1594/pangaea.917361',title=geonet.TITLE.format('3014'),publisher='PANGAEA',typ='Dataset',
              relatedIdentifiers=[dict(relationType='IsPartOf',relatedIdentifierType='DOI',relatedIdentifier=geonet.PARENT)],
              geoLocations=[{'geoLocationBox':dict(northBoundLatitude=35.87365,southBoundLatitude=35.87364,
                                                   eastBoundLongitude=140.14550,westBoundLongitude=140.14549)}])
        row=geonet.member(obj)
        self.assertEqual((row[0],row[4]),('3014','box-center'))
        self.assertAlmostEqual(row[2],35.873645)
        self.assertRaises(ValueError,geonet.checked,[row])
        obj['attributes']['geoLocations'][0]['geoLocationBox']['westBoundLongitude']=139.1
        self.assertRaises(ValueError,geonet.member,obj)
        obj['attributes']['relatedIdentifiers'][0]['relationType']='Cites'
        self.assertIsNone(geonet.member(obj))

class Harvest(unittest.TestCase):
    def test_snapshot_counts_only_distinct_dois_in_consecutive_windows(self):
        first={'10.5281/zenodo.12345678',KEY}
        published=dep.reconcile({2011:set(),2010:first},STAMP,1)
        self.assertEqual(dep.summary(published),dict(start=2010,through=2011,records=2,pages=3,cutoff=STAMP))
        self.assertNotIn('zenodo.',json.dumps(published))
        self.assertEqual(dep.reconcile({2010:list(sorted(first)),2011:set()},STAMP,1),published)
        with self.assertRaises(ValueError):dep.reconcile({2010:first,2011:{KEY}},STAMP,1)
        with self.assertRaises(ValueError):dep.reconcile({2010:first,2012:set()},STAMP,1)
        old=published['years'][0]
        for k,v in (('pages',1),('doiSha256','a'),('records',9),('query',''),('year',2009)):
            with self.subTest(k=k),self.assertRaises(ValueError):
                dep.summary(dict(published,years=[{**old,k:v}]))
        with self.assertRaises(ValueError):dep.summary(dict(published,total=6))
        with self.assertRaises(ValueError):dep.summary(dict(published,query='*'))

    def test_archive_resumes_verified_pages_and_rejects_repeated_cursor(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(dep.time,'sleep'),patch.object(dep,'get') as get:
            first=page(deposit(),total=2,cursor='abc')
            second=page(deposit('10.5281/zenodo.12345678'),total=2)
            get.side_effect=[first,page(deposit(),total=2,cursor='abc')]
            self.assertRaises(ValueError,dep.archive,Path(tmp),2025,STAMP,1)
            self.assertFalse(list(Path(tmp).glob('*/verified.json')))
            get.side_effect=[second]
            self.assertEqual(len(dep.archive(Path(tmp),2025,STAMP,1)),2)
            self.assertEqual(get.call_args.args[1]['page[cursor]'],'abc')
            get.reset_mock()
            self.assertEqual(len(dep.archive(Path(tmp),2025,STAMP,1)),2)
            get.assert_not_called()

    def test_verified_pages_never_silently_replaced(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(dep.time,'sleep'),patch.object(dep,'get')as get:
            get.return_value=page(deposit())
            dep.archive(Path(tmp),2025,STAMP)
            part=next(Path(tmp).glob('*/1.json.gz'))
            get.reset_mock()
            part.write_bytes(b'changed')
            self.assertRaisesRegex(ValueError,'changed',dep.archive,Path(tmp),2025,STAMP)
            part.unlink()
            self.assertRaisesRegex(ValueError,'Missing',dep.archive,Path(tmp),2025,STAMP)
            get.assert_not_called()

    def test_repository_count_growth_restarts_with_the_same_time_bounds(self):
        with patch.object(dep.time,'sleep'),patch.object(dep,'get')as get:
            rows=[deposit('10.5281/zenodo.'+str(1922600+i),typ='Dataset')for i in range(202)]
            changed=[page(*rows[:200],total=201,cursor="a"),page(rows[-2],rows[-1],total=202)]
            get.side_effect=changed+[page(*rows[:200],total=202,cursor="b"),page(*rows[200:],total=202)]
            p=update.Probe('repositories')
            dep.window(p,'created','2025-11-01',STAMP,time.monotonic()+120)
            self.assertEqual(p.status()['status'],'ok')
            self.assertEqual(len(p.rows),202)
            self.assertEqual(len({r['id']for r in p.rows}),202)
            self.assertEqual(get.call_args_list[0],get.call_args_list[2])
            get.side_effect=changed+[page(rows[0])]
            p=update.Probe('repositories')
            dep.window(p,'created','2025-11-01',STAMP,time.monotonic()+120)
            self.assertNotEqual(p.status()['status'],'ok')
            self.assertFalse(p.rows)

    def test_primary_datacite_feed_restarts_without_mixing_identifiers(self):
        stamp=iso(now())
        rows=[deposit('10.5281/zenodo.'+str(1678100+i),typ='Dataset',created=stamp)for i in range(52)]
        first=[page(*rows[:50],total=51,cursor='a'),page(*rows[-2:],total=52)]
        with patch.object(dep.time,'sleep'),patch.object(update,'get')as get:
            # A new DOI can be inserted on page 1. The change is detected on page 2.
            get.side_effect=first+[page(*rows[2:],total=52,cursor='b'),page(*rows[:2],total=52)]
            p=update.Probe('dc')
            update.dc_stream(p,page_size=50)
            self.assertEqual(p.status()['status'],'ok')
            self.assertEqual(len(p.rows),52)
            self.assertEqual({r['id']for r in p.rows},{r['id']for r in rows})
            self.assertEqual(get.call_args_list[0],get.call_args_list[2])
            for repeat in ([page(rows[0])], [page(*rows[:50],total=52,cursor='b'),page(*rows[49:],total=53)]):
                get.side_effect=first+repeat
                p=update.Probe('dc',{'success':STAMP})
                update.dc_stream(p,page_size=50)
                self.assertNotEqual(p.status()['status'],'ok')
                self.assertEqual(p.status()['success'],STAMP)
                self.assertIn('changed deposit count',p.problems)

    def test_live_cursor_preserves_query_and_rejects_loops(self):
        stamp=iso(now())
        rows=[deposit('10.5281/zenodo.'+str(4833200+i),typ='Dataset',created=stamp)for i in range(51)]
        with patch.object(dep.time,'sleep'),patch.object(update,'get')as get:
            for token in ['abc%2Bz','1',None]:
                get.reset_mock();get.side_effect=[page(*rows[:50],total=51,cursor=token),page(rows[50],total=51)]
                p=update.Probe('dc')
                update.dc_stream(p,page_size=50)
                self.assertEqual(get.call_args_list[0].args[1]['page[cursor]'],'1')
                if token=='abc%2Bz':
                    self.assertEqual(get.call_args_list[1].args[1]['page[cursor]'],'abc+z')
                    self.assertEqual(get.call_args_list[0].args[1]['query'],get.call_args_list[1].args[1]['query'])
                    self.assertEqual((p.status()['status'],len(p.rows)),('ok',51))
                else:
                    self.assertEqual((p.status()['status'],get.call_count),('partial',1))
                    self.assertNotIn('success',p.status())
        self.assertFalse(dep.cursor_after({'links':{'next':'https://external.invalid/dois?page[cursor]=a'}},set()))

    def test_created_plus_updated_refuses_partial_success(self):
        with patch.object(dep.time,'sleep'),patch.object(dep,'get')as get:
            current=iso(now())
            record=deposit(typ='Software',created=current,updated=current)
            get.side_effect=[page(record)]+[page(record,total=2)]*3
            probe=update.Probe('repositories')
            dep.monitor(probe,True)
            self.assertEqual(probe.status()['status'],'partial')
            self.assertNotIn('success',probe.status())
            self.assertIn('descriptions.description:',get.call_args_list[0].args[1]['query'])
            self.assertIn('updated:[',get.call_args_list[1].args[1]['query'])
            self.assertTrue(all(p['kind']=='data' for p in probe.rows))
            get.side_effect=[page(record,record)]
            probe=update.Probe('repositories')
            dep.monitor(probe)
            self.assertEqual(probe.status()['status'],'failed')

if __name__=='__main__':unittest.main()
