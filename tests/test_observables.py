"""Signals that do not name a catalogue earthquake still have to be physical."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import serials as s
from library import public

def paper(title,body=''):
    return dict(id='10.1029/2020gl087376',kind='article',date='2020-01-01',
        title=title,sources=['Crossref'],authors=['Tester'],basis='published',
        journal='Geophysical Research Letters',_abstract=body)

class Methods(unittest.TestCase):
    def check(self,p):
        q=s.candidate(p)
        self.assertIsNotNone(q,p['title'])
        self.assertEqual(q['events'],[])
        stored=public(q)
        self.assertNotIn('_abstract',stored)
        self.assertTrue(s.qualifies(stored))
        return stored

    def test_terrestrial_waveform_titles(self):
        for title in (
            'Seismological observations on energy dissipation in the crust and uppermost mantle',
            'Structure and dynamics of lithosphere and asthenosphere in Asia: a seismological perspective',
            'Broadband seismological data and long-period signals',
            'Full-waveform inversion for crustal velocity model building',
            'Seismic imaging of the lithosphere beneath Hudson Bay',
            'Shear wave anisotropy of the mantle beneath Peru',
            'Basal micro-earthquakes and tremor for ice stream mechanics',
            'Source time functions of glacial earthquakes in Greenland',
            'Complex force history of a calving-generated glacial earthquake derived from broadband seismic inversion'):
            self.assertTrue({'waveform','source'} & set(self.check(paper(title))['tags']),title)
        for title in (
            'Seismological observations on the crust of Mars',
            'Seismological data and urban population displacement',
            'Physics of glacier sliding and the life cycle of ice shelves',
            'Public health after glacial earthquakes',
            'Seismo-acoustic signals of the Baumgarten gas explosion detected by the AlpArray seismic network',
            'Ab initio constraints from seismological observations of lower mantle iron',
            'Full waveform inversion for velocity model building in oil fields and coal mining'):
            self.assertIsNone(s.candidate(paper(title)),title)

    def test_process_target_and_abstract_evidence(self):
        title='Kinematically consistent models of viscoelastic stress evolution'
        raw='We calculate Coulomb stress changes around a fault zone using aftershock data.'
        stored=self.check(paper(title,raw))
        self.assertEqual(set(stored['scopeSignals']),{'seismicData','faultProcess'})
        self.assertEqual(stored['tags'],['cycle'])
        self.assertFalse(s.qualifies(dict(stored,abstractAvailable=False)))
        for name, body in (
            ('Dilational deformation of faults','We consider earthquakes.'),
            ('Mechanisms of cellular stress',raw),
            ('Vertical-Slice Ocean Tomography With Seismic Waves',
             'We reconstruct travel times of seismic waves to map water temperatures.'),
            ('Tracking Groundwater Levels Using the Ambient Seismic Field',
             'Our GPS data constrain vertical displacement fields in nearby aquifers.')):
            self.assertIsNone(s.candidate(paper(name,body)),name)
        self.assertIn('geodesy',self.check(paper('Deformation of faults in eastern Anatolia',
                    'GNSS constraints on slip rates from measured horizontal velocities.'))['tags'])

    def test_technical_title(self):
        for name in (
            'High-Resolution Surface Velocities and Strain for Anatolia From Sentinel-1 InSAR and GNSS Data',
            'Urban Near-Surface Seismic Monitoring Using Distributed Acoustic Sensing',
            'Strain budget of the Ecuador–Colombia subduction zone: A stochastic view',
            'Seismic Azimuthal Anisotropy Beneath the Alaska Subduction Zone',
            'Seismic Monitoring of the European Arctic Using Three-Component Array Processing',
            'Listening to Tsunami Waves Induced by Glacier Calving',
            'New methodology for computing tsunami generation by subaerial landslides: Application to the 2015 Tyndall Glacier landslide, Alaska'):
            self.check(paper(name))
        self.check(paper('Intraplate deformation and strain partitioning constrained by a dense GNSS network',
            'We mask seasonal subsidence due to groundwater extraction.'))
        for name in ('Seismic Observations of Four Thunderstorms Using an Underground Fiber-Optic Array',
                'Long-term evolution of the Sulzberger Ice Shelf: Insights from 74-year observations and volcanic tsunami-induced calving',
                'Real-time GNSS satellite clocks',
                'GNSS Precise Point Positioning for navigation',
                'Urban land subsidence and velocity fields derived from InSAR',
                'InSAR ground displacements of raised peatlands',
                'Vertical GNSS motion and migration of ice streams',
                'Ionospheric monitoring using GPS radio occultation',
                'Solar wind foreshock bubbles observed in the magnetosheath',
                'Tsunami wave propagation and evacuation behavior in glacier communities'):
            self.assertIsNone(s.candidate(paper(name)),name)
        self.assertIsNone(s.candidate(paper('Long-term InSAR deformation time series','We monitor coal mining subsidence.')))

    def test_interior_evidence_cannot_establish_location(self):
        for title,abstract in (
            ('Hemispherical anisotropic patterns of the Earth’s inner core','We find travel-time anomalies in seismic waves and study their paths.'),
            ('Basaltic reservoirs in the Earth’s mantle transition zone','We invert measurements of travel times and amplitudes of seismic waves.'),
            ('Invisible water in subducted crust','We measured sound velocities at 7 GPa and report seismic velocity anomalies.'),
            ('Shear heating along subduction zones','Heat flow observations constrain friction on the plate interface.')):
            item=paper(title,abstract)
            item.update(journal=s.PNAS,id='10.1073/pnas.1234567890')
            stored=self.check(item)
            self.assertTrue(stored['scopeSignals'])
            self.assertFalse(s.qualifies(dict(stored,title='Biochemical transport in the liver')))
            self.assertFalse(s.qualifies(dict(stored,abstractAvailable=False)))
            self.assertFalse(s.qualifies(dict(stored,scopeSignals=stored['scopeSignals'][:1])))
            self.assertFalse(s.candidate(dict(item,_abstract='A broad conceptual discussion.')))
        self.assertIsNone(s.candidate(paper('Lower mantle structure on Mars','We invert travel times of seismic waves recorded on Mars.')))
        self.assertIsNone(s.candidate(paper('The human auditory cortex','We invert travel times of seismic waves.')))

if __name__=='__main__':unittest.main()
