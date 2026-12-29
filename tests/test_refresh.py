"""Regression cases for partial harvests and bilingual geography."""
import sys
from pathlib import Path
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from library import Index, DATA, jsonlines, files, text, public, CONFIG, read
from notes import translated_title, glossary
from update import Probe, journal, resume_searches, sweep_checkpoint

class Queue(unittest.TestCase):
    def test_late_case_queries_resume_without_marking_failures(self):
        queries=[('Huining','a'),('Baqing','b'),('Kamchatka','c')]
        prev={'status':'partial','queries':['Huining','Baqing'],'covered':['Huining']}
        self.assertEqual(resume_searches(queries,prev),[queries[2],queries[1]])
        self.assertEqual(resume_searches(queries,prev,'Huining')[0],queries[0])
        p=Probe('rotate',prev,completed=['Kamchatka','extra'])
        self.assertEqual(sweep_checkpoint(p,queries),['Huining','Kamchatka'])
        p.completed.append('Baqing')
        self.assertFalse(sweep_checkpoint(p,queries))
        self.assertEqual(resume_searches(queries,{'status':'ok'}),queries)

    def test_priority_and_rotation(self):
        cursor=[];seen=set()
        for news in range(4):
            p=Probe('wee',rotation=cursor)
            rows=['new-'+str(news),*list(range(11))]
            batch=list(p.batches(rows,5,str))
            self.assertEqual(batch[0],rows[0])
            self.assertEqual(5,len(set(batch)))
            seen.update(batch)
            cursor=p.rotation
            self.assertTrue(all(len(k)==20 and 'new-' not in k for k in cursor))
        self.assertTrue(set(range(11)).issubset(seen))
        self.assertEqual(list(p.batches([2],5,str)),[2])
        self.assertFalse(p.rotation)

    def test_partial_requests_do_not_consume_tail(self):
        p=Probe('dd')
        self.assertEqual(next(p.batches('abcdef',4,str)),'a')
        p=Probe('dd',rotation=p.rotation)
        self.assertEqual(list(p.batches('abcdef',4,str)),list('bcde'))
        self.assertEqual(list(p.batches('abcdfe',4,str)),list('fabc'))

    def test_detail_across_restarts(self):
        def rows(*args):
            return [dict(title='2024年乌什地震研究',id=str(i),date='2024',basis='year',url='https://example.com/'+str(i)) for i in range(12)]
        checkpoint=[];seen=[]
        with patch('update.toc',side_effect=rows),patch('update.get',return_value='<html>'),patch('update.time.sleep'),patch('update.publisher_details',side_effect=lambda r,h:seen.append(r['id'])):
            for turn in range(3):
                p=Probe('dd',rotation=checkpoint)
                journal(p,{})
                self.assertEqual(12,p.total)
                checkpoint=p.rotation
        self.assertEqual(set(seen),{str(i)for i in range(12)})
        self.assertEqual(15,len(seen))

    def test_no_repeat_after_rate_limit_and_retry_catalogue_timeouts(self):
        import fetch
        from urllib.error import HTTPError
        sample=[{'magnitude':4.1}]
        with patch('fetch._bounded',side_effect=[TimeoutError(),sample]) as request,patch('fetch.time.sleep'):
            self.assertEqual(fetch.quakes('cenc',None,None,0),sample)
            self.assertEqual(request.call_count,2)
        row=dict(title='2024年乌什地震研究',id='10.2000/test',date='2024',basis='year',url='https://example.org/detail')
        for err,expected,calls in [(TimeoutError(),'ok',3),(HTTPError(row['url'],429,'Limited',{},None),'partial',2)]:
            with patch('fetch._bounded',side_effect=['index',err,'abstract']) as request,patch('update.toc',return_value=[row]),patch('update.time.sleep'),patch('update.publisher_details') as detail:
                p=Probe('dz')
                journal(p,{})
                self.assertEqual(p.status()['status'],expected)
                self.assertEqual(request.call_count,calls)
                self.assertEqual(detail.call_count,int(expected=='ok'))
                self.assertEqual(len(p.rows),1)

class Locations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ix=Index(list(jsonlines(DATA/'events.jsonl')))
    def match(self,title):
        return set(self.ix.assign(dict(title=title,kind='article',date='2026-12-28')))
    def test_same_day_two_districts(self):
        self.assertEqual(self.match('2025年银川4.8级地震震源机制'),{3045})
        self.assertEqual(self.match('2025年银川4.6级地震震源机制'),{3046})
        self.assertEqual(self.match('2025年银川4.8级和4.6级地震强震动'),{3045,3046})
        self.assertEqual(self.match('2025年1月2日银川市金凤区4.6级地震'),{3046})
        self.assertFalse(self.match('2025年银川地震'))
        self.assertFalse(self.match('The 2025 Mw 4.8 Yinchuan earthquake'))
    def test_translation_preserves_places(self):
        self.assertFalse(translated_title('The 2023 M4.9 Wenchuan earthquake','2023年甘肃白银平川区4.9级地震'))
        self.assertFalse(translated_title('The 2024 Ms 7.1 Wusu earthquake','2024年乌什Ms7.1地震'))
        self.assertTrue(translated_title('The 2024 Ms 7.1 Wushi earthquake','2024年乌什Ms7.1地震'))
        self.assertTrue(translated_title('The 2025 Mw 7.1 Tingri earthquake','2025年定日Mw7.1地震'))
        self.assertFalse(translated_title('The 2025 Ms 7.1 Tingri earthquake','2025年定日Mw7.1地震'))
        self.assertEqual(glossary(dict(events=[],title='云南漾濞地震的研究'),{}),'漾濞=Yangbi')
        self.assertEqual(text('门源地震<?Pub _newline?>构造研究'),'门源地震构造研究')
    def test_multievent_evidence(self):
        w=files()
        for suffix,ids in [('20221124002',{683,2453}),('20230420001',{2604,2622}),('20240229001',{977,996,2223}),('20240122001',{2005,2609,2612})]:
            key='10.20000/j.1000-0844.'+suffix
            self.assertEqual(set(w[key]['events']),ids)
            self.assertEqual(len(w[key]['proof']),len(ids))
            self.assertEqual(set(self.ix.assign(w[key])),ids)
            self.assertNotIn('_abstract',public(w[key]))
    def test_editorial_changes_round_trip(self):
        t=read(CONFIG/'titles.json')
        w=files()
        for key,value in t.items():
            if key in w and not w[key].get('publisherTitle'):
                self.assertEqual(value,w[key].get('translation'),key)
