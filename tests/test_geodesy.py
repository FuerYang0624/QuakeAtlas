from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import geodesy as j
import update, metadata, serials


class Geodesy(unittest.TestCase):
    code = '10.11947/j.JGGS.2022.0106'
    title = 'Normal Fault Slips of the March 2021 Greece Earthquake Sequence from InSAR Observations'
    path = j.SERIES + 'stage_page?stage=5&id=' + j.ID + '&issueIndex=1998188295801556994&issn=' + j.ISSN
    archive = f'<div class="archive-no"><a href="{path}">Volume 5, Issue 1</a></div>'
    issue = f"""<div class="v4-article-list-item">
        <div class="v4-article-title"><a href="/article/{code}">{title}</a></div>
        <div class="v4-article-author">Song, <span class="show-auth-more-btn">[...], </span>
          <span class="show-auth-more">Yu, </span>Li</div>
        <div class="v-article-publish-time">Published: 20 March 2022 2022, 5(1): 1-9</div></div>"""
    body = ''.join(f'<meta name="citation_{n}" content="{value}">' for n,value in
                   [('doi',code),('issn',j.ISSN),('journal_title',j.NAME),('title',title),
                    ('publication_date','2022/3/20')]) + '<div class="v4-art-abstract"><p>' + (
                        'A coseismic displacement field was inverted for fault slip. '*4) + '</p></div>'

    def test_issue_identity(self):
        self.assertEqual(j.issues(self.archive),[((5,1),j.BASE + self.path)])
        for x in [self.archive.replace(j.ID,'other'),self.archive.replace('href="/','href="//bad.example/')]:
            with self.assertRaises(ValueError):j.issues(x)
        p=j.issue(self.issue,(5,1))[0]
        self.assertEqual((p['id'],p['date'],p['authors']),(self.code.lower(),'2022-03-20',['Song','Yu','Li']))
        self.assertTrue(serials.qualifies(p))
        with self.assertRaises(ValueError):j.issue(self.issue,(5,2))
        with self.assertRaises(ValueError):j.issue(self.issue.replace('10.11947','10.2222'),(5,1))
        self.assertIn('_abstract',j.detail(p,self.body))
        for val in (j.NAME, j.ISSN, self.code, self.title,'2022/3/20'):
            with self.assertRaises(ValueError):j.detail(p,self.body.replace(val,'wrong'))

    def test_reject_unconfirmed_abstract_without_losing_issue(self):
        probe=update.Probe('jggs',{})
        with patch.object(j,'get',side_effect=[self.archive,self.issue,self.body.replace(self.code,'10.1000/x')]), \
                patch.object(j.time,'sleep'):
            j.monitor(probe,False,{})
        self.assertEqual((len(probe.rows),probe.status()['status']),(1,'partial'))
        self.assertNotIn('_abstract',probe.rows[0])

    def test_receipts_and_rotation(self):
        import publisher_issues as issues
        receipt=issues.read(issues.PATH)
        actual=issues.compact(receipt)
        self.assertGreaterEqual(actual['jggs']['records'],166)
        self.assertGreaterEqual(actual['castdd']['records'],339)
        section=receipt['journals']['jggs']
        first=next(v for v in section if v['volume']!=5)
        url=first['url']
        first['url']='https://example.org/'
        with self.assertRaises(ValueError):issues.compact(receipt)
        first['url']=url
        section.append(first)
        with self.assertRaises(ValueError):issues.compact(receipt)

    def test_backfill_review(self):
        self.assertEqual(metadata.serial_title('Chigaku Zasshi (Jounal of Geography)'),'Journal of Geography (Chigaku Zasshi)')
        self.assertFalse(metadata.BAD.search('Review of finite-fault rupture models'))
        for v in ('Review of manuscript on fault slip', 'Review of the book on seismology','Review of egusphere-2022-212','Book review: tsunami'):
            self.assertTrue(metadata.BAD.search(v))
