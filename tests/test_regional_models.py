from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import regional_models as r
import update


class RegionalModels(unittest.TestCase):
    jp = """<table><tr><th>日時</th><th>マグニチュード</th><th>デジタルデータ</th></tr>
    <tr><td>2016/04/16 01:25</td><td>熊本</td><td>7.3</td>
    <td><a name="degital_data" data-name="src_nied_160416Kumamoto_v3c.txt">Link</a></td>
    <td><a href="/ja/inversion/Kumamoto_20160416/inversion/">説明</a></td></tr>
    <tr><td><a name="degital_data" data-name="src_nied_160416Kumamoto_v3rp.txt">Link</a></td>
    <td><a href="/ja/inversion/Kumamoto_20160416/inversion_rp/">説明</a></td></tr>
    </table>"""
    quake = """<quakeml xmlns="urn:example"><eventParameters>
    <event publicID="smi:nz.org.geonet/2016p858000">
    <preferredOriginID>F1</preferredOriginID><preferredMagnitudeID>M1</preferredMagnitudeID>
    <origin publicID="F0"/><origin publicID="F1">
    <time><value>2016-11-13T11:02:56Z</value></time>
    <latitude><value>-42.6</value></latitude><longitude><value>173.1</value></longitude>
    </origin><magnitude publicID="M1"><mag><value>7.8</value></mag></magnitude>
    </event></eventParameters></quakeml>"""
    csv = ('segment,lon (deg),lat (deg),depth (m),slip (m),strike,dip,rake,t,l,w\n'
           '1.0,172,-43,4000,2.59,10,40,130,0,1,1\n'
           '2,173,-41,800,0.2,14,37,130,0,1,1\n')

    def test_japan(self):
        a,b=r.japan(self.jp)
        self.assertEqual(a['t'],b['t'])
        self.assertEqual(a['t'],'2016-04-15T16:25:00Z')
        self.assertNotEqual(a['file'],b['file'])
        good=dict(id=3,t='2016-04-15T16:24:55Z',m=7.0,lat=32.8,lon=130.8)
        self.assertEqual(r.unique([good],a,r.matches_japan),3)
        self.assertIsNone(r.unique([good,dict(good,id=4)],a,r.matches_japan))
        self.assertFalse(r.matches_japan(a,dict(good,lon=95.8)))
        for change in (self.jp.replace('2016/04/16','2016/04/17'),
                       self.jp.replace('src_nied_160416','src_nied_160417'),
                       self.jp.replace('href="/ja','href="https://other.test/ja')):
            with self.assertRaises(ValueError):r.japan(change)

    def test_keep_previous_models_if_archive_shrinks(self):
        output={}
        with patch.object(r,'get',return_value=self.jp):
            with self.assertRaises(ValueError):r.load_japan(update.Probe('nied',{}),output)
        self.assertEqual(output,{})
        with self.assertRaises(ValueError):r.directories({'truncated':True,'sha':'0'*40,'tree':[]})

    def test_day_boundary_and_ids(self):
        k='2016p858000'
        item=r.event_xml(self.quake,k)
        self.assertEqual(r.asdate(item['t']).astimezone(r.NZ_ZONE).strftime('%Y%m%d'),'20161114')
        self.assertTrue(r.matches_nz(item,dict(item,t='2016-11-13T11:02:59Z')))
        self.assertFalse(r.matches_nz(item,dict(item,t='2016-11-13T11:05:21Z')))
        self.assertFalse(r.matches_nz(item,dict(item,lon=169.1)))
        for xml in [self.quake.replace('F1</','F0-1</'),self.quake.replace(k,'2016p000000'),
                    self.quake.replace('11:02:56Z','11:02:56'),'<!DOCTYPE root>'+self.quake]:
            with self.assertRaises(ValueError):r.event_xml(xml,k)

    def test_units_and_identity(self):
        fsp='% EventTAG: 2016p858000\n'
        m=r.patches(self.csv,fsp,'2016p858000')
        self.assertEqual(m,dict(patches=2,segments=2,peak=2.59))
        for v in (self.csv.replace('800,','24000000,'),self.csv.replace('slip (m)','slip')):
            other=r.patches(v,fsp,'2016p858000')
            self.assertNotIn('peak',other)
            self.assertTrue(other['unitsPending'])
        for v in (self.csv.replace('2.59','nan'),self.csv.replace('1.0,','1.5,')):
            with self.assertRaises(ValueError):r.patches(v,fsp,'2016p858000')
        with self.assertRaises(ValueError):r.patches(self.csv,fsp,'2011p123456')
