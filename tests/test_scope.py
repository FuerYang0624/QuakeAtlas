"""A verified earthquake, including a new small one, is not subject evidence."""
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import discover
from associate import topics,terms
import intake
import leads
from scope_filter import reason, verify, assess_abstract
from metadata import merge, record
from library import public,reading_matches

def work(title, journal='Example', key='10.1234/unit'):
    return dict(id=key,kind='article',title=title,journal=journal,authors=['A. Example'],
                date='2023-06-03',basis='online',sources=['Crossref'])

class EarthScope(unittest.TestCase):
    def test_blank_registry_title_needs_the_exact_publisher_record(self):
        from metadata import crossref, FIELD_REPORTS
        key='10.4116/jaqua.50.153'
        journal=FIELD_REPORTS[key]['journal']
        blank={'type':'journal-article','DOI':key,'title':[''],'container-title':[journal],
               'published':{'date-parts':[[2011]]},'author':[{'given':'Y','family':'Nagahashi'}]}
        p=crossref(blank)
        self.assertEqual(p['title'],FIELD_REPORTS[key]['title'])
        self.assertIn('J-STAGE',p['sources'])
        self.assertEqual(p['date'],'2011-06-01')
        self.assertEqual(reason(p),'')
        self.assertEqual(reason({**p,'id':'10.1234/unreviewed'}),'unconfirmed')
        self.assertEqual(reason({**p,'title':p['title']+'追補'}),'unconfirmed')
        self.assertIsNone(crossref({**blank,'container-title':['Different journal']}))
        self.assertIsNone(crossref({**blank,'published':{'date-parts':[[2012]]}}))
        self.assertIsNone(crossref({**blank,'update-to':[{'type':'correction'}]}))
        changed=crossref({**blank,'title':['Tsunami evacuation behaviour after the Tohoku earthquake']})
        self.assertNotIn('J-STAGE',changed['sources'])
        self.assertTrue(reason(changed))

    def test_pohang_storage_schedules_are_separate_from_induced_seismicity(self):
        title='Improved injection schedules of CO2 for Pohang basin'
        self.assertEqual(reason(work(title)),'application')
        self.assertFalse(reason(work(title+' constrained by focal mechanisms of induced earthquakes')))
        self.assertFalse(reason(work('Fault reactivation and induced seismicity during CO2 injection')))

    def test_jsprs_recovers_the_verified_byline_and_preserves_date_precision(self):
        from metadata import crossref, FIELD_REPORTS
        key='10.4287/jsprs.55.166'
        spec=FIELD_REPORTS[key]
        x={'type':'journal-article','DOI':key,'title':[''],'container-title':[spec['journal'].lower()],
           'published':{'date-parts':[[2016]]}}
        p=crossref(x)
        self.assertEqual((p['date'],p['title'],p['authors']),('2016',spec['title'],spec['authors']))
        self.assertIn('J-STAGE',p['sources'])
        newer=crossref({**x,'title':['A new earthquake deformation paper']})
        self.assertNotIn('J-STAGE',newer['sources'])
        self.assertFalse(newer['authors'])

    def test_remote_sensing_back_projection_is_not_earthquake_stacking(self):
        for title in ('A fast back-projection algorithm for strip-map SAR imaging',
                      'Recursive sidelobe minimization for synthetic aperture sonar backprojection',
                      'Fast back projection for GPR data','基于反投影的合成孔径雷达成像'):
            self.assertEqual(reason(work(title,'Remote Sensing')),'application',title)
        for title in ('Seismic back-projection imaging of earthquake rupture using regional waveforms',
                      'Joint analysis of teleseismic backprojection and SAR coseismic displacements',
                      '结合雷达同震形变和反投影的地震震源破裂过程'):
            self.assertFalse(reason(work(title,'Remote Sensing')),title)

    def test_new_journal_impact_and_meeting_filters(self):
        for title in (
            'Prediction formula for liquefaction-induced building settlements during the 2018 Hualien earthquake',
            'Effect of river sediment deposited after the 2016 Kumamoto earthquake on the suspended sediment concentration'):
            self.assertEqual(reason(work(title)), 'application', title)
        for title in (
            'Speech from Professor Zhang at the 2023 Annual Academic Meeting on Earthquake Hazard',
            'A report on the national symposium on Advances in Earthquake Science',
            '訂正: 大規模地震時の地表面地震動'):
            self.assertEqual(reason(work(title)), 'editorial', title)
        self.assertFalse(reason(work('Coseismic displacement and residual ground deformation in the 2023 Turkey earthquake')))

    def test_social_endpoints_and_seismology_terminology(self):
        for title in ('Disaster subcultures and the 2007 Solomon Islands earthquake and tsunami',
                      'Measuring tsunami resilience using the theory of springs',
                      'Influence of earthquake source location on individual seismic risk'):
            self.assertEqual(reason(work(title,'Geosciences')),'social',title)
        for title in ('Epidemic type aftershock sequence exponential productivity',
                      'Reconstructing fault slip from GNSS and leveling after the 2016 central Italy earthquakes',
                      'Surface rupture and co-seismic slip along the Philippine Fault in Leyte'):
            self.assertFalse(reason(work(title,'Geosciences')),title)

    def test_remote_sensing_product_and_earth_observation_are_different(self):
        for title in ('Multiclass post-earthquake building assessment integrating optical and SAR satellite imagery',
                      'Block-based damage assessment of the 2012 Ahar-Varzaghan earthquake through SAR remote sensing',
                      'GIS-based assessment of vulnerability to landslide hazards in Lushan earthquake-stricken areas',
                      'Seismic performance assessment of structures in Malatya Province after the earthquake',
                      'Seismic performance of RC buildings subjected to mainshock-aftershock ground motions',
                      '基于全极化Radarsat-2影像的建筑物震害评估'):
            p=work(title,'Remote Sensing')
            p['terms']=['InSAR']
            self.assertTrue(reason(p),title)
            p['_abstract']='We classified building damage in satellite imagery from GNSS and SAR observations. Ground deformation was available from another study.'
            assess_abstract(p)
            self.assertTrue(reason(p))
        for title in ('Classification of surface ruptures from InSAR ground deformation',
                      'Earthquake building damage assessment and measured coseismic displacement from GNSS',
                      'Evaluation of ground motions and seismic performance of RC buildings after the Kahramanmaras earthquakes',
                      'Integrating strong ground motion simulation with satellite observations for seismic damage assessment'):
            self.assertFalse(reason(work(title,'Remote Sensing')),title)

    def test_datacite_queries_include_observations_and_filter_by_type(self):
        from unittest.mock import patch
        from update import dc_stream,Probe
        p=Probe('dc')
        with patch('update.get',return_value={'data':[],'meta':{'total':0}}) as fetch:
            dc_stream(p)
        q=fetch.call_args.args[1]['query']
        for term in ('titles.title:InSAR','titles.title:NISAR','titles.title:"地震"',
                     'titles.title:"海啸"','titles.title:"余震"','titles.title:aftershocks',
                     'titles.title:rupture','types.resourceTypeGeneral:(Dataset OR Preprint OR ConferencePaper OR Report)',
                     ' AND created:['):
            self.assertIn(term,q)
        self.assertEqual(p.status()['status'],'ok')

    def test_place_and_year_in_a_radar_title_are_only_a_lead(self):
        from associate import Index
        from catalogue import DATA,jsonlines
        ix=Index(list(jsonlines(DATA/'events.jsonl')))
        raw=dict(work('2026 Baqing InSAR and Offset data','Zenodo'),kind='data',sources=['DataCite'],
                 date='2026-12-29',basis='issued')
        for title in (raw['title'],'2026 年巴青 InSAR 位移场数据'):
            ix.leads={}
            self.assertFalse(intake.collect([dict(raw,title=title)],ix))
            self.assertEqual(ix.leads[raw['id']]['events'],[3387])
        for title in ('2026 Baqing InSAR land subsidence offsets','2026 Baqing InSAR urban building displacement data',
                      'Baqing InSAR and offset data','2026 Baqing InSAR offset data for a scenario',
                      '2026 Baqing Glacier surface displacements with InSAR'):
            ix.leads={}
            self.assertFalse(intake.collect([dict(raw,title=title)],ix),title)
            self.assertFalse(ix.leads,title)
        self.assertEqual(set(ix.assign(dict(raw,title='2026 Baqing Mw 7.0 InSAR and Offset data'))),{3387})
        self.assertEqual(set(ix.assign(dict(raw,title='2026 Baqing Mw 5.7 InSAR and Offset data'))),{3397})
        self.assertFalse(ix.assign(dict(raw,title='2026 Baqing Mw 8.6 InSAR and Offset data')))
        self.assertFalse(ix.assign(dict(raw,date='2026-10-01')))
        self.assertEqual(set(ix.assign(dict(raw,title='2026 Baqing Aftershock and Focal Mechanism Catalog'))),{3387})

    def test_earthquake_as_scenario_or_observable(self):
        # A Hayward scenario is a load input. A Nankai GIS map can be about
        # people at risk rather than a measurement of seismic or ocean waves.
        p=work('Application of simulated ground motions to assessing the distribution of building archetype risk for an M7 Hayward Fault earthquake')
        self.assertEqual(reason(p),'application')
        for title in ('Empirical fragility curves for non-residential buildings from the Canterbury earthquake sequence',
                      'Railway fragility curves constructed due to aftermath of the Tohoku earthquake and tsunami',
                      'Characteristics of buildings damage due to Tohoku earthquake and tsunami in Iwate prefecture',
                      'Building seismic design parameters in Mataram using Lombok earthquake ground motion'):
            self.assertEqual(reason(work(title,'Earthquake Science')),'application')
        p=work('Tectonic vulnerability and tsunami risk along the Nankai Trough: an integrated GIS-based assessment')
        self.assertEqual(reason(p),'unconfirmed')
        p['_abstract']='We estimate population exposure and socio-spatial indicators. The hazard scenarios use finite fault models and tsunami propagation.'
        assess_abstract(p)
        self.assertTrue(reason(p))
        for title in ('Tsunami risk and vulnerability from a GIS-based analysis and tsunami source inversion',
                      'Tsunami source inversion using tide gauge waveforms in the Nankai Trough',
                      'Ground motion records from smartphone MEMS accelerometers during an earthquake'):
            self.assertFalse(reason(work(title)),title)

    def test_edition_link_requires_surviving_event_evidence(self):
        source=dict(work('Rupture process of the 2023 earthquake'),events=[10],proof=['标题地名 · 年份'])
        copied=dict(source,kind='preprint',id='10.1234/early',proof=['版本关联'],
                    events=[20],related=[source['id']])
        items={p['id']:p for p in (copied,source)}
        intake.reconcile_versions(items)
        self.assertEqual(items[copied['id']]['events'],[10])
        self.assertEqual(copied['events'],[20])
        del items[source['id']]
        self.assertFalse(list(intake.documents(items)))
        held={}
        intake.reconcile_versions(items,held)
        self.assertFalse(items)
        self.assertEqual(held,{copied['id']:'association'})

    def test_coseismic_time_is_distinct_from_epicentre(self):
        from notes import typeset,consistent_subject,translated_title
        self.assertEqual(typeset('震中区共震位移和震中滑移','Coseismic slip near the epicenter'),'震中区同震位移和同震滑移')
        self.assertEqual(typeset('震中位移','Epicentral displacement after coseismic slip'),'震中位移')
        self.assertEqual(typeset('震中位置与共震滑动','Coseismic slip at depth'),'震中位置与同震滑动')
        self.assertEqual(typeset('成都地震','Chengduo earthquake'),'称多地震')
        self.assertEqual(typeset('成都地震','Chengdu earthquake'),'成都地震')
        self.assertFalse(translated_title('成都地震','Chengduo earthquake'))
        self.assertFalse(consistent_subject('Chengduo earthquake','成都市地震'))

    def test_do_not_import_catalogue_ordinals_or_predictive_claims(self):
        from notes import glossary,consistent_subject,translated_title,typeset
        src='The 2026 Venezuela earthquake doublet'
        for suffix in ('和 II 发生后','与Ⅱ的滑动','、II','及 Ⅱ 后',' II 的形变'):
            line='2026 年委内瑞拉双震'+suffix
            self.assertFalse(translated_title(line,src))
            self.assertFalse(consistent_subject(src,line))
        self.assertEqual(glossary(dict(title=src,events=[1,2]),{1:'Venezuela=委内瑞拉双震Ⅰ',2:'Venezuela=委内瑞拉双震Ⅱ'}),'')
        self.assertTrue(consistent_subject(src,'双震之后研究 II 型断裂。'))
        self.assertEqual(typeset('委内瑞拉地震双震'),'委内瑞拉双震')
        self.assertTrue(translated_title('地震前的剪切应变变化','Shear strain variations before the earthquake'))
        self.assertFalse(translated_title('地震的前兆','Shear strain variations before the earthquake'))
        self.assertTrue(translated_title('地震前兆研究','Earthquake precursor studies'))
        self.assertFalse(translated_title('地震前兆的地质证据','Geological evidence of an earlier earthquake'))

    def test_subject_matters_more_than_instrument_location_and_model_vocabulary(self):
        for title in ('Constraining families of dynamic models with geodetic and strong ground motion data',
                      'Geophysical imaging of liquefaction at a boys high school after the earthquake',
                      'Rapid determination of source parameters of the earthquake in emergency response'):
            self.assertFalse(reason(work(title,'Geophysical Journal International')),title)
        for title in ('Anxiety in families after the earthquake',
                      'School attendance after a damaging earthquake',
                      'Clinical response and trauma among hospital staff after the earthquake'):
            self.assertTrue(reason(work(title,'Geophysical Journal International')),title)
        self.assertIn('geodesy',topics('Satellite gravimetry and geoid changes'))
        self.assertIn('swot',topics('Ocean altimetry after an earthquake'))
        self.assertNotIn('SWOT',terms('Ocean altimetry after an earthquake'))

    def test_regional_studies_need_a_specific_rupture(self):
        from associate import Index
        from catalogue import DATA,jsonlines
        ix=Index(list(jsonlines(DATA/'events.jsonl')))
        r=work('The magnetic basement in the earthquake-affected Changning area')
        self.assertFalse(ix.assign(r))
        p=work('Shallow and intermediate depth earthquakes in the Hindu Kush region')
        p.update(date='2017-11-01')
        self.assertFalse(ix.assign(p))
        a=work('Rupture directivity of small earthquakes in the Changning region')
        self.assertFalse(ix.assign(a))
        a['_abstract']='Using a dense array, we measured the aftershocks following the 2019 Ms 6.0 mainshock.'
        self.assertIn(ix.bykey['us600041ry'],ix.assign(a))

    def test_later_abstract_can_correct_a_place_only_match(self):
        from associate import Index
        from catalogue import DATA,jsonlines
        ix=Index(list(jsonlines(DATA/'events.jsonl')))
        new=work('Estimation of the Source Parameters of the Flores Earthquake and Their Correlation to Aftershocks')
        new.update(date='2025-09-02')
        known=intake.collect([new.copy()],ix)
        old=known[new['id']]
        self.assertEqual((old['events'],old['proof']),([2354],['标题地名']))
        for text in ('The main shock occurred on 27 February 2015.',
                     'On February 27, 2015, a Flores earthquake struck the island.',
                     '2015年2月27日，弗洛勒斯发生地震。'):
            held={}
            q=dict(new,_abstract='Method and data description. '*20+text)
            self.assertFalse(intake.collect([q],ix,known,held),text)
            self.assertEqual(held,{new['id']:'association'})
        for text in ('Scenes were acquired on 27 February 2015.',
                     'We compared an earlier earthquake of 27 February 2015.',
                     'The main shock occurred on 14 December 2021.', ''):
            out=intake.collect([dict(new,_abstract=text)],ix,known,{})
            self.assertEqual(out[new['id']]['events'],[2354],text)
        strong=dict(old,proof=['震例核对'])
        out=intake.collect([dict(new,_abstract='The main shock occurred on 27 February 2015.')],
                           ix,{new['id']:strong},{})
        self.assertEqual(out[new['id']]['proof'],['震例核对'])
        self.assertEqual(old['events'],[2354])

    def test_title_does_not_move_old_measurements_to_a_different_earthquake(self):
        old=dict(work('GNSS observations of the Norcia earthquake'),events=[9],tags=['geodesy'],
                 proof=['title match'],terms=['GNSS'],abstractAvailable=True,model='Qwen3-4B',
                 _abstract='The 2016 Norcia earthquake was measured with GNSS.',
                 zh='旧版导读',en='Old guide',translation='旧版题名')
        new=work('Waveforms of earthquakes at an unnamed study site')
        changed=merge(new,old)
        for field in ('events','_abstract','terms','proof','tags','zh','en','translation','abstractAvailable'):
            self.assertNotIn(field,changed)
        ix=Mock()
        ix.assign.return_value={}
        held={}
        self.assertFalse(intake.collect([new],ix,{old['id']:old},held))
        self.assertEqual(held,{new['id']:'association'})
        ix.assign.return_value={12:'updated link'}
        revised=intake.collect([new],ix,{old['id']:old},held)
        self.assertEqual(revised[new['id']]['events'],[12])
        self.assertNotIn('GNSS',revised[new['id']]['terms'])
        self.assertFalse(held)

    def test_historic_region_and_mining_earthquake_are_not_modern_event_names(self):
        from associate import Index
        from catalogue import DATA,jsonlines
        ix=Index(list(jsonlines(DATA/'events.jsonl')))
        for title in ('Analysis of natural mineral earthquake and blast based on HHT',
                      'Reconstruction of the 1820 Flores Sea earthquake',
                      'Analysis of the 1693 Noto earthquake in Italy',
                      'Paleotsunami data in South-Central Chile',
                      'Seismic clusters and repeating earthquakes in Central Chile',
                      'Paleo-earthquakes in the Kuril Trench based on Late-Holocene tsunami deposits'):
            self.assertFalse(ix.assign(dict(work(title),date='2026-10-15')),title)
        self.assertIn(ix.bykey['official20110311054624120_30'],
                      ix.assign(work('The 2011 Tohoku earthquake and tsunami deposits in Japan')))

    def test_human_impact_and_infrastructure_outcomes_are_not_physical_observations(self):
        for title in ('Collision impact force from a tsunami wave on a drifting castaway',
                      'Vulnerability assessment of urban pipeline networks under soil liquefaction',
                      'Communication and use of aftershock forecasts from the Kaikoura earthquake',
                      'Lethality level analysis of secondary landslides after the earthquake',
                      'Piso blando, una falla común en el terremoto de Pedernales',
                      'Vulnerability of physical infrastructure network components to tsunami damage'):
            self.assertTrue(reason(work(title,'Seismological Research Letters')),title)
        for title in ('Evaluating an operational aftershock forecasting model',
                      'Omni-directional input energy spectrum of seismic sequence and performance of bridges in Yangbi earthquake',
                      'Geodetic source inversion and the distribution of fault slip at the bridge site'):
            self.assertFalse(reason(work(title,'Seismological Research Letters')),title)

    def test_background_tsunamigenic_earthquake_is_not_a_tsunami_study(self):
        title='Dike propagation during a volcanic earthquake swarm'
        history='The region experienced large tsunamigenic earthquakes in the past.'
        self.assertNotIn('tsunami',topics(title,history))
        self.assertIn('tsunami',topics(title,history+' We model tsunami propagation.'))
        self.assertIn('tsunami',topics('A tsunamigenic event',history))
        self.assertIn('tsunami',topics('Slip near the trench','We infer shallow tsunamigenic slip.'))

    def test_endpoint_and_publication_type(self):
        for title in ('Loss analyses associated with the secondary effect in earthquake',
                      'Inelastic responses of buildings under ground shaking',
                      'Water supply pipeline damage after the earthquake'):
            self.assertEqual(reason(work(title,'Earthquake Science')),'application')
        p=record('Crossref','10.1029/2025eo250144','article',
                 'T\ufffdrkiye-Syria Temblors Reveal Missing Piece in Earthquake Physics',[], 'Eos','2025','online')
        self.assertEqual(p['kind'],'report')
        self.assertTrue(p['title'].startswith('Türkiye-Syria'))

    def test_explicitly_unavailable_measurements_are_not_method_evidence(self):
        text='This table lacks event identifiers, timestamps, coordinates, waveforms, and metadata.'
        self.assertNotIn('waveform',topics('Alert classification',text))
        for note in ('No GNSS, InSAR or waveforms were available.',
                     'GNSS and InSAR data were unavailable.',
                     'We do not use GNSS or InSAR observations.',
                     '未使用高频GNSS和地震波形，缺少InSAR资料。'):
            self.assertFalse(terms('',note),note)
            self.assertNotIn('waveform',topics('',note))
            p=dict(work('An event in the mountains'),_abstract=note+' The rupture process was our motivation for this analysis.')
            assess_abstract(p)
            self.assertNotIn('scopeSignals',p)
        for note in ('No slip was observed in GNSS data.','We found no GNSS signal.',
                     'InSAR was unavailable, but local GNSS detected uplift.',
                     '没有使用地震波形，采用GNSS约束滑动分布。'):
            self.assertEqual(terms('',note),['GNSS'],note)
        self.assertNotIn('GNSS',terms('Recovery without high-rate GNSS using waveforms'))
        self.assertIn('waveform',topics('Recovery without high-rate GNSS using waveforms'))
        self.assertIn('InSAR',terms('Inversion','No GNSS stations. We use InSAR.'))

    def test_observed_arrivals_and_reviewed_revision(self):
        regional='Regional stations within 800 km recorded overlapping arrivals.'
        city='No local strong-motion records were available.'
        self.assertNotIn('waveform',topics('Camera displacement',city))
        self.assertIn('waveform',topics('Camera displacement',city+' '+regional))
        self.assertIn('waveform',topics('Strong-Motion Attenuation in a Basin from Densely Distributed Records',city))
        self.assertNotIn('synthesis',topics('地表破裂','上述成果发表于综合性学术期刊。'))
        self.assertIn('InSAR',terms('Satellite radar interferometry of caldera displacement'))
        self.assertIn('waveform',topics('Geomagnetic variations','Seismic Rayleigh waves generated acoustic waves.'))
        p=work('A ground-motion reconstruction')
        note=dict(sourceTitle=p['title'],sourceRevision=0)
        self.assertTrue(reading_matches(p,note))
        self.assertFalse(reading_matches(dict(p,title='A reply'),note))
        self.assertFalse(reading_matches(dict(p,revision=2),note))
        self.assertTrue(reading_matches(p,{}))

    def test_notices_are_not_scientific_papers(self):
        for title in ('Call for papers on the Tohoku earthquake','IAG Newsletter',
                      'Introduction to the Focus Section on the 2015 Gorkha Earthquake',
                      'SSA News and Notes', '特刊征稿：青藏高原地震'):
            self.assertTrue(reason(work(title,'Earthquake Science')))
        self.assertFalse(reason(work('A review of rupture models for the Tohoku earthquake','Science')))

    def test_endpoints_and_ambiguous_reviews_take_priority_over_earth_journals(self):
        # Real false positives include publications in water and geology venues.
        for title, journal in [
            ('Indoor radon concentrations following an earthquake sequence', 'Environmental Geochemistry and Health'),
            ('Groundwater microbial communities in response to a crustal earthquake','Journal of Hydrology'),
            ('Earthquakes, sediment additions and the response of urban stream communities','Marine and Freshwater Research'),
            ('Land suitability of agriculture due to flow liquefaction after the earthquake','E3S Web of Conferences'),
            ('Ranking the seismic risk of earthquake-prone communities of the Apennines','INGV'),
            ('On the causes and consequences of two devastating earthquakes in Türkiye','Geology and Environment'),
            ('Science for Earthquake Risk Reduction','Earthquake Science'),
            ('Law enforcement and land problems after tsunami and liquefaction', 'Geology'),
            ('Daily staying patterns after the 2016 earthquake from mobile phone GPS data','Earthquake Science'),
            ('日本大地震后居民出行研究','地球物理学报'),
            ('震后社区脆弱性调查及重建政策分析','地震地质'),
            ('Regional building damage assessment based on strong-motion records','Earthquake Science'),
            ('Damage on water supply systems by liquefaction after earthquakes','Seismology'),
            ('Suitable storage areas for estimated demolished waste using InSAR after the earthquake','Geomatics'),
            ('River levees reinforced with steel sheet pile during an earthquake','Engineering'),
        ]:
            with self.subTest(title=title):
                p=dict(work(title,journal),terms=['GPS'],_abstract='The sources were compared with media reports of infrastructure damage and economic losses.')
                assess_abstract(p)
                self.assertTrue(reason(p))
        p=work('Causes and consequences of two devastating earthquakes','Geology and Environment')
        p['_abstract']='We use GNSS and coseismic vertical displacement observations to constrain the sequence.'
        assess_abstract(p)
        self.assertFalse(reason(p))
        self.assertEqual(set(p['scopeSignals']),{'motion','geodesy'})

    def test_physical_studies_using_interdisciplinary_sources_survive(self):
        for title,journal in [
            ('3D co-seismic surface displacements measured by DInSAR and MAI of the 2017 Sarpol Zahab earthquake','International Journal of Environmental Research and Public Health'),
            ('Using texts and photos from social networks for developing seismic intensity maps of the Samos earthquake','EGU'),
            ('Modeling the Sources of the 2018 Palu, Indonesia, Tsunami Using Videos From Social Media','Journal of Geophysical Research: Solid Earth'),
            ('Fusing damage proxy maps with geospatial models for seismic ground failure estimation','EGU'),
            ('Coseismic soil radon response to the earthquake and fault slip','Journal of Hydrology'),
            ('Correspondence of strong ground motions and damage to houses and buildings in the Tohoku earthquake','Engineering'),
            ('Impact of communal irrigation on the 2018 Palu earthquake-triggered landslides','Nature Geoscience'),
            ('SWOT observations and tide gauges constrain a tsunami source','Science'),
        ]:
            self.assertFalse(reason(work(title,journal)),title)

    def test_medical_and_social_studies_stay_out(self):
        for title in (
            'Earthquake exposure and PTSD after the 2023 Türkiye earthquake',
            'Hemorrhagic Ulcers after the 2011 earthquake and tsunami',
            'Casualty reduction and evacuation after the 2011 Japan tsunami',
            'Community response to the earthquake and tsunami warning',
            'Effect of earthquake sequences on catastrophe bond pricing',
            'The 2011 earthquake, tsunami and nuclear crisis: the embassy response',
            '2014年云南鲁甸6.5级地震致人死亡情况分析',
            '缅甸地震人员死亡快速评估与经验死亡率模型修正',
            '网络地震信息传播差异与政策启示',
            'Anxiety of healthcare workers following the earthquake doublet',
            'Psychological symptoms among nurses following the 2023 earthquakes',
            'Children with post-traumatic stress after the Gorkha earthquake',
            'Hypertension and hospital visits after seismic shaking',
            'Changes in people’s housing after the earthquake',
            'Impact of induced seismicity on the housing market in Pohang',
            'Aftershock sequence and loss of employment',
            'Survey of evacuation after a destructive tsunami',
            'Social media discussion of the Kahramanmaras earthquake sequence',
            '2023 年土耳其双震后医疗救治及创伤后应激反应',
            '积石山地震后学校灾后重建和应急救援',
            '地震动强度对灾后居民心理健康的影响',
            '甘肃积石山6.2级地震人口热力分析',
            '基于手机位置数据的四川九寨沟地震人流分析',
            'Hypothermia and associated countermeasures in tsunami disasters',
            'Organizing pneumonia after inhalation of tsunami sludge',
            'Lombok’s Tsunami and Stock Abnormal Returns',
            '2023 Kahramanmaraş depremleri ve depremzedelerde sağlık sorunları',
            '東日本大震災津波の避難行動に関する調査',
        ):
            with self.subTest(title=title):
                p=dict(work(title),_abstract='GNSS ground deformation from earthquakes',
                       terms=['GNSS'],translation='地震波反演',tags=['source'])
                self.assertIn(reason(p),('health','social'))
                with self.assertRaises(ValueError):verify([p])
        self.assertEqual(reason(work('The 2023 earthquake sequence','Psychiatry and Neurological Sciences')),'health')
        self.assertTrue(reason(work('The 2023 earthquake: implications for tomorrow')))

    def test_observations_take_priority_over_ambiguous_vocabulary(self):
        for title in (
            'Ground motion at Portoviejo during the 2016 Mw 7.8 Jama-Pedernales earthquake',
            'Ground motion and soil liquefaction in the city of Jama',
            'Strong ground motions recorded at a hospital following the 2023 earthquake',
            'Shaking intensity data from macroseismic questionnaires',
            'Tsunami surges in Hawaii after the Chile earthquake',
            'Epidemic-type aftershock sequence modeling in Japan',
            'Using GNSS and InSAR to estimate slip distribution',
            'P-wave back-projection, rupture velocity and source mechanism',
            'SWOT and tide gauge observations of tsunami propagation',
            'Geological mapping and liquefaction after an earthquake',
            'Dynamic triggering along the Dead Sea transform',
            'Aftershocks following the earthquake near the Dead Sea',
            'Seismic velocity recovery following the Gorkha earthquake',
            'Tsunami run-up in the Noto Peninsula',
            'On tsunami deposit identification and boulder transport',
            'Remote observation of tsunami inundation using SWOT',
            '津波波形から見た津波の伝播',
            '双差定位揭示巴青余震分布和断层几何',
            '利用地震波形和大地测量联合反演有限断层滑动分布',
            '2025年勘察加地震海啸源反演',
            '震源区构造演化与活动断层地质调查',
        ):
            self.assertFalse(reason(work(title)),title)

    def test_tsunami_in_the_background_needs_more_evidence(self):
        p=work('Following the 2011 earthquake and tsunami in Japan')
        self.assertEqual(reason(p),'unconfirmed')
        p['_abstract']='潮位計および全国港湾海洋波浪情報網の波浪計で観測された津波波形を解析した。能登半島地震は日本海で発生した。'
        assess_abstract(p)
        self.assertFalse(reason(p))
        self.assertIn('tsunami',p['scopeSignals'])
        self.assertIn('ocean',p['scopeSignals'])

    def test_mapping_survey_is_not_a_medical_journal_article(self):
        p=record('OpenAlex','10.14866/ajg.2012a.0_100018','article','Survey of tsunami inundation',[],
                 'The American Journal of Gastroenterology','2012','indexed')
        self.assertEqual((p['kind'],p['journal']),('conference','日本地理学会発表要旨集'))
        self.assertFalse(reason(p))
        self.assertTrue(reason(work('Zooplankton community response to the 2011 tsunami')))
        self.assertTrue(reason(work('Impact of tsunami propagation on macroinvertebrate communities')))

    def test_ambiguous_title_needs_independent_original_evidence(self):
        text='The focal mechanism and aftershock distributions and GNSS offsets constrain the fault geometry.'
        p=dict(work('Results for the 2025 Mw 8.8 event'),_abstract=text,revision=1)
        self.assertEqual(reason(p),'unconfirmed')
        assess_abstract(p)
        self.assertEqual(set(p['scopeSignals']),{'mechanism','geodesy','fault'})
        self.assertFalse(reason(p))
        clean=public(p)
        self.assertFalse(reason(clean))
        self.assertNotIn('_abstract',clean)
        self.assertNotIn('scopeSignals',merge(dict(work(p['title']),revision=2),clean))
        self.assertNotIn('scopeSignals',merge(dict(work('Corrected title'),revision=1),clean))
        for value in ('We examined the source parameters of this earthquake, especially its focal mechanism.',
                      'We surveyed patients in regional hospitals. '+text,'This study evaluates structural fragility. '+text):
            p['_abstract']=value
            assess_abstract(p)
            self.assertEqual(reason(p),'unconfirmed')
        for title in ('Health implications of earthquakes','Earthquake and social inequality'):
            subject=dict(work(title),_abstract=text,abstractAvailable=True,scopeSignals=list(clean['scopeSignals']))
            self.assertIn(reason(subject),('health','social'))
            assess_abstract(subject)
            self.assertNotIn('scopeSignals',subject)
        self.assertTrue(reason(dict(work('A new observation'),abstractAvailable=True,scopeSignals=['motion','guessed'])))

    def test_multidisciplinary_wave_model_and_seismic_catalogue(self):
        p=dict(work('The 2025 Kamchatka Earthquake and Tsunami'),
               _abstract='We compared seismic catalog data, tsunami simulation, and evacuation records for the event.')
        assess_abstract(p)
        self.assertFalse(reason(p))
        p['_abstract']+=' The evacuation took place in summer.'
        assess_abstract(p)
        self.assertFalse(reason(p))
        p['_abstract']+=' Main findings on PTSD and mental health of patients.'
        assess_abstract(p)
        self.assertTrue(reason(p))

    def test_changed_metadata_never_reuses_an_old_subject_for_a_new_revision(self):
        ix=Mock()
        ix.assign.return_value={1:'verified'}
        p=dict(work('Results for the 2025 Mw 8.8 event'),events=[1],proof=['verified'],tags=['source'],
               scopeSignals=['rupture','geodesy'],terms=[],abstractAvailable=True,revision=1)
        known={p['id']:p}
        held={}
        partial=dict(work(p['title']),revision=1,_abstract='Metadata truncated here.')
        self.assertEqual(intake.collect([partial],ix,known,held),known)
        self.assertEqual(held,{})
        newer=dict(work('Patient outcomes after the 2025 earthquake'),revision=2)
        self.assertFalse(intake.collect([newer],ix,known,held))
        self.assertEqual(held,{p['id']:'health'})
        self.assertEqual(known[p['id']]['scopeSignals'],['rupture','geodesy'])

    def test_cross_source_recheck_versions_and_small_quakes(self):
        excluded=dict(work('Mental health after the 2023 Mw 7.8 Türkiye earthquake'),
                      related=['10.1234/waveforms'])
        ix=Mock()
        ix.assign.return_value={1:'verified'}
        p=work('Focal mechanism of the 2023 Türkiye earthquake',key='10.1234/waveforms')
        self.assertEqual(set(intake.collect([excluded,p],ix)),{p['id']})
        self.assertFalse(list(discover.prefilter([excluded],{})))
        self.assertFalse(list(leads.available({excluded['id']:dict(excluded,events=[1])},{},[{'id':1}],{},[])))
        self.assertEqual(ix.assign.call_count,1)
