"""Check NOAA clock, duplicate files and identity without using network data."""
from pathlib import Path
from unittest.mock import patch
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import sea_level as sl
from update import Probe
from fetch import read,RateLimited
DIR='20250729_kamchatka'
F='dart21413_20250727to20250803_meter.txt'
TEXT="""208.0 2025 07 27 00 00 00 9999.00 5.1 9999.00 0.00
210.4 2025 07 29 12 00 00 5.2 5.1 0.1 0.00
210.4 2025 07 29 12 00 00 5.3 5.1 0.2 0.00
211.2 2025 07 30 06 00 00 5.4 5.1 0.3 0.00"""
def quake(**kw):
    e=dict(t='2025-07-29T23:24:52Z',lat=52.5,lon=160.32,m=8.8,ncei=10923,
           wave={'id':6044,'valid':4},solutions={'usgs':{'id':'us6000qw60'}})
    return {**e,**kw}
class Check(unittest.TestCase):
    def test_complete_index(self):
        data=read(sl.SERIES)
        self.assertGreaterEqual(sum(map(len,data.values())),296)
        for k,v in data.items():self.assertEqual(len(sl.checked_files(k,v)),len(v))
        self.assertEqual({x[0] for x in data['20120411_Sumatra']},{'23227_from_20120411_000000.txt','23401_from_20120411_000000.txt'})
        for k,d in sl.CORRECTIONS.items():self.assertEqual(read(sl.EVENTS)[k]['utc'][:10],d)

    def test_dart_timestamp_and_safe_filenames(self):
        self.assertEqual(sl.file_names('<a href="../'+F+'">1</a><a href="'+F+'">2</a><a href="https://other/'+F+'">3</a>'),[F])
        row=sl.inspect(DIR,F,TEXT)
        self.assertEqual(row[1:],[ '21413','2025-07-27T00:00:00Z','2025-07-30T06:00:00Z',4,1,1])
        with self.assertRaises(ValueError):sl.checked_files(DIR,[row,row])
        for t in (TEXT.replace('2025','2024'),TEXT.replace('211.2','invalid'),TEXT.replace('07 30','07 28'),TEXT.replace('5.3','nan'),'<html>',TEXT+' 4'):
            with self.assertRaises(ValueError):sl.inspect(DIR,F,t)

    def test_three_catalogue_ids_date_and_unambiguous_event_are_required(self):
        ar={DIR:[sl.inspect(DIR,F,TEXT)]}
        self.assertEqual(len(list(sl.bindings(ar,[quake()]))),1)
        for q in ([quake(),quake()],[quake(ncei=2)],[quake(solutions={})],[quake(t='2025-07-30T00:00:00Z')],[quake(wave={'id':123,'valid':4})]):
            self.assertFalse(list(sl.bindings(ar,q)))

    def test_pmel_confirmation(self):
        key='kamchatka20250729'
        body='events[70] = [52.512, 160.324, "July 29, 2025", "Kamchatka, Russia", 8.8, "<a href=\\"https://nctr.pmel.noaa.gov/kamchatka20250729/\\">PMEL Event Page</a>"];'
        ix=sl.pmel_index(body)
        self.assertEqual(list(ix),[key])
        self.assertFalse(sl.pmel_index(body.replace('.gov/','.gov.other/')))
        html='<title>Tsunami event 2025</title>at 2025-07-29 23:24:52 (UTC)'
        row=sl.pmel_page(key,ix[key],html)
        self.assertEqual(sl.event_links({key:row},[quake()]),{'6044':key})
        for ls in ([quake(lon=-160)],[quake(),quake()],[quake(m=6)],[quake(t='2025-07-29T23:28:54Z')],[quake(ncei=None)]):
            self.assertFalse(sl.event_links({key:row},ls))
        with self.assertRaises(ValueError):sl.pmel_page(key,ix[key],html.replace('07-29','07-28'))
        with self.assertRaises(ValueError):sl.pmel_page('guerrero20140418',ix[key],html)

    def test_failed_list_does_not_remove_cached_entries(self):
        for fn in (sl.update_pages,sl.update_files):
            out={}
            with patch.object(sl,'get',return_value='<a>NA</a>'),self.assertRaises(ValueError):fn(Probe('test'),out)
            self.assertFalse(out)
        task=Probe('dart')
        directory=''.join('<a href="'+k+'/"></a>'for k in sl.ARCHIVES)
        entries=read(sl.SERIES)[DIR]
        listing=''.join('<a href="'+q[0]+'"></a>'for q in entries+[('dart11111_meter.txt',)])
        with patch.object(sl.time,'sleep'),patch.object(sl,'get',side_effect=[directory,listing,RateLimited('60')]),self.assertRaises(RateLimited):
            sl.update_files(task,out)
        self.assertEqual(out,{})
        self.assertFalse(task.periods)
        with patch.object(sl.time,'sleep'),patch.object(sl,'get',side_effect=[directory,listing,TEXT]):
            sl.update_files(task,out)
        self.assertEqual(len(out['series'][DIR]),len(entries)+1)
        self.assertIn(DIR,task.periods)
