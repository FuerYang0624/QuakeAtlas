"""HEP index dates, DOI corroboration, article headings, and throttling."""
import sys, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from china import HEP,ISSUES,toc,publisher_details
from metadata import merge
import update

def entry(title,k,url,year='2025'):
    return f"""<li class="noselectrow"><div class="j-title-1"><a href="{url}">{title}</a></div>
        <div class="j-author"></div><span class="j-volumn">{year}, 46(2)</span>
        <a class="j-doi">https://doi.org/{k}</a></li>"""

class Catalogue(unittest.TestCase):
    def test_future_issue(self):
        k='10.20000/j.1000-0844.20250414001'
        title='基于震害模拟及现场调查的银川4.8级、4.6级地震震害分析'
        link='https://cjournal.hep.com.cn/1000-0844/CN/'+k
        s=entry(title,k,link,'2029')
        with patch('china.now',return_value=update.asdate('2026-12-29T04:00:00Z')):
            row,=toc(s,'hep')
            self.assertEqual((row['date'],row['basis']),('2026-12-29','seen'))
            body=f"""<meta name="citation_doi" content="{k}"><meta name="citation_title" content="{title}">
                <meta name="citation_publication_date" content="2027/01/28">
                <meta name="citation_online_date" content="2026/11/26">
                <meta name="citation_author" content="甲"><meta name="citation_author" content="乙">
                <meta name="citation_journal_title" content="地震工程学报"><meta name="citation_abstract" content="{'震害分布'*36}">
                <p class="main_content_top_title">{title}</p>
                <p class="main_content_top_title">Damage from the Yinchuan <i>M</i>4.8 and <i>M</i>4.6 earthquakes</p>"""
            publisher_details(row,body)
            self.assertEqual((row['date'],row['basis'],row['authors']),('2026-11-26','online',['甲','乙']))
            self.assertTrue(row['publisherTitle'] and row['_abstract'])
            self.assertIn('M4.8 and M4.6',row['translation'])
            for bad in [body.replace('银川','滇西'),body.replace('地震工程学报','错误期刊'),body.replace(k,k+'4')]:
                with self.assertRaises(ValueError):publisher_details(row,bad)
        with patch('china.now',return_value=update.asdate('2027-01-01T10:00:00Z')):
            issue,=toc(entry(title,k,link,'2027'),'hep')
            self.assertEqual((issue['date'],issue['basis']),('2027','published'))
            for first,second in ((issue,row),(row,issue),(issue,merge(issue,row))):
                combined=merge(first,second)
                self.assertEqual((combined['date'],combined['basis']),('2026-11-26','online'))
            self.assertEqual(merge(dict(issue,title='不同的研究'),row)['date'],'2027')
            self.assertEqual(merge(dict(issue,revision=2),row)['date'],'2027')
            self.assertEqual(merge(dict(issue,date='2027-01-28'),row)['date'],'2027-01-28')
        for bad in [s.replace('hep.com.cn','example.org'),s.replace('org/'+k,'org/'+k+'8'),s.replace('/CN/','/other/')]:
            with self.assertRaises(ValueError):toc(bad,'hep')

    def test_case_preserving_url(self):
        k='10.19994/j.cnki.WEE.2026.0036'
        url='https://cjournal.hep.com.cn/1007-6069/CN/'+k
        issue=entry('震区地震动场地放大效应',k,url,'2026')
        item,=toc(issue,'wee')
        self.assertEqual((item['id'],item['url']),(k.lower(),url))
        with self.assertRaises(ValueError):toc(issue,'hep')

    def test_old_byline(self):
        from china import hep_authors
        self.assertEqual(hep_authors(['宋泽尧, 万永革，关兆萱、顾培苑']),['宋泽尧','万永革','关兆萱','顾培苑'])
        self.assertEqual(hep_authors(['Doe, Jane','李文']),['Doe, Jane','李文'])

    def test_host_throttle(self):
        tasks={k:update.Probe(k)for k in HEP}
        with patch.object(update,'journal',side_effect=update.RateLimited()) as request:
            update.hep_stream(tasks,{},{})
        request.assert_called_once()
        self.assertTrue(all('HTTP 429' in p.problems for p in tasks.values()))
