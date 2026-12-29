"""Offline regression cases for institution-provided rapid research reports."""
import unittest,sys,ssl
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from fieldnotes import listing,detail,monitor,IGP,match
from fetch import issuer_context
from update import Probe
from library import public

class Bulletins(unittest.TestCase):
    title='2026年10月22日西藏巴青县7.0级地震科技支撑简报'
    url='https://www.cea-igp.ac.cn/kydt/123456.html'
    body='<div class="newsinfo"><p class="title">'+title+'</p>发布时间：2026-10-23<div class="info_Z"><p>'+('利用远震体波反演震源破裂过程，核对震源机制和余震位置。'*6)+'</p><p>联系方式：仅用于测试。</p></div></div>'

    def test_directory_scope(self):
        page=(f'<a href="../kydt/123456.html">{self.title}</a>'
              f'<a href="//invalid.example/kydt/123457.html">{self.title}</a>'
              f'<a href="/kydt/123458.html">{self.title}研讨会</a>')
        self.assertEqual(listing('igp',page),{'igp-123456':self.url})
        self.assertEqual(listing('gec','<a href="/index/view-1234.html">四川高县5.5级地震科考成果进展</a>'
                 '<a href="/index/view-1235.html">高县5.5级地震科考成果研讨会</a>'),
                 {'gec-1234':'https://www.gec.ac.cn/index/view-1234.html'})
        with self.assertRaises(ValueError):listing('igp','<html>service unavailable</html>')

    def test_use_report_day_and_drop_contact(self):
        p=detail('igp',self.url,self.body)
        self.assertEqual((p['date'],p['kind'],p['journal']),('2026-10-23','report',IGP))
        self.assertNotIn('联系方式',p['_abstract'])
        self.assertNotIn('_abstract',public(p))
        with self.assertRaises(ValueError):detail('igp',self.url.replace('www.','blog.'),self.body)

    def test_polling_and_replay(self):
        html=f'<a href="{self.url}">{self.title}</a>'
        probe=Probe('igp',{})
        with patch('fieldnotes.time.sleep'),patch('fieldnotes.get',side_effect=[html,self.body,html])as get:
            monitor(probe,{})
            self.assertEqual([x['id'] for x in probe.rows],['igp-123456'])
            replay=Probe('igp',{})
            monitor(replay,{'igp-123456':probe.rows[0]})
            self.assertFalse(replay.rows)
            self.assertEqual(get.call_count,3)

    def test_same_day_same_title_two_origins(self):
        from library import Index,DATA,jsonlines
        ix=Index(list(jsonlines(DATA/'events.jsonl')))
        title='2026年5月18日广西柳州市柳南区5.2级地震科技支撑简报'
        for tm,expected in [('00时21分04秒',[3283]),('21时44分25秒',[3285]),('06时00分',[])]:
            p=dict(title=title,url=self.url,_abstract=f'北京时间2026年5月18日{tm}，北纬24.37度，东经109.26度。')
            self.assertEqual(list(match(p,ix)),expected)
        alaska=dict(title='2025年7月17日美国阿拉斯加州以南海域 7.3级地震科技支撑简报',
             url=self.url,_abstract='北京时间2025年7月17日04时37分在北纬54.55度,西经160.7度。')
        self.assertEqual(list(match(alaska,ix)),[3131])

    def test_issuer_is_not_a_trust_anchor(self):
        context=issuer_context()
        self.assertTrue(context.check_hostname)
        self.assertEqual(context.verify_mode,ssl.CERT_REQUIRED)
        self.assertFalse(context.verify_flags & ssl.VERIFY_X509_PARTIAL_CHAIN)
