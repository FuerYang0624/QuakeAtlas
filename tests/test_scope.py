"""A verified earthquake, including a new small one, is not subject evidence."""
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import discover
import intake
import leads
from scope_filter import reason, verify

def work(title, journal='Example', key='10.1234/unit'):
    return dict(id=key,kind='article',title=title,journal=journal,authors=['A. Example'],
                date='2023-06-03',basis='online',sources=['Crossref'])

class EarthScope(unittest.TestCase):
    def test_medical_and_social_studies_stay_out(self):
        for title in (
            'Earthquake exposure and PTSD after the 2023 Türkiye earthquake',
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
            'Strong ground motions recorded at a hospital following the 2023 earthquake',
            'Shaking intensity data from macroseismic questionnaires',
            'Tsunami surges in Hawaii after the Chile earthquake',
            'Epidemic-type aftershock sequence modeling in Japan',
            'Using GNSS and InSAR to estimate slip distribution',
            'P-wave back-projection, rupture velocity and source mechanism',
            'SWOT and tide gauge observations of tsunami propagation',
            'Geological mapping and liquefaction after an earthquake',
            '双差定位揭示巴青余震分布和断层几何',
            '利用地震波形和大地测量联合反演有限断层滑动分布',
            '2025年勘察加地震海啸源反演',
            '震源区构造演化与活动断层地质调查',
        ):
            self.assertFalse(reason(work(title)),title)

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
