"""A shared number does not prove a shared date, quantity, method, or source mechanism."""
from pathlib import Path
import sys, unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import evidence as ev
from notes import numbers_supported,clean_output,translated_title,reusable,repair_prompt
from cloud_notes import validated,close_choice

class PhysicalEvidence(unittest.TestCase):
    def test_cautious_language_does_not_supply_numbers(self):
        self.assertTrue(numbers_supported('The change may be transient.', 'A transient change is possible.'))
        self.assertFalse(numbers_supported('5 km','This may be a depth change.'))
        self.assertTrue(numbers_supported('2015年5月','May 2015'))
        self.assertTrue(numbers_supported('5月24日','24 May'))
        self.assertTrue(numbers_supported('5月','May 2nd'))
        self.assertTrue(numbers_supported('5月与6月','May–June'))
        self.assertFalse(ev.contradiction('矩张量反演','A moment seismic tensor inversion'))

    def test_day_month_and_multi_event_lists(self):
        for source,prose in [
            ('6 February 2023', '2023 年 2 月 6 日'),
            ('2024/12/06 震源区', '6 Dec 2024'),
            ('2023-02-06','February 6th, 2023'),
            ('24 August and 30 October 2016','2016 年 8 月 24 日和 10 月 30 日'),
            ('July 4 and 5, 2019', '2019年7月4日、5日'),
            ('2012 May 20–29','2012年5月20日至29日'),
            ('29 March and 5 May 2015','2015年3月29日和5月5日'),
            ('25/04/2015','25 April 2015'),
            ('August/24/2016','2016年8月24日'),
            ('2015 April 25','2015年4月25日')
        ]:
            with self.subTest(source=source):self.assertFalse(ev.date_conflict(prose,source))
        for fake in ('2023年6月2日','2023年2月30日','2023年2月5日'):
            self.assertTrue(ev.date_conflict(fake,'The earthquake of 6 February 2023'))
        self.assertFalse(ev.dates('Mw 6.4 November 2019 Albania earthquake'))
        self.assertFalse(ev.dates('2019 年 11 月 6.4 级阿尔巴尼亚地震'))
        self.assertTrue(ev.date_conflict('2024 年 12 月 12 日','2024/12/06'))
        self.assertTrue(ev.date_conflict('2023 年 2 月 6 日','A catalogue of 6 shocks in 2 regions in 2023'))

    def test_no_title_can_borrow_an_instrument_from_the_abstract(self):
        title='The 2021 earthquake in Qinghai'
        self.assertFalse(translated_title('2021 年青海地震的海啸反演',title))
        self.assertFalse(translated_title('青海 2021 年地震的双差定位结果',title))
        self.assertFalse(translated_title('2021 年青海地震的有限断层模型',title))
        self.assertFalse(translated_title('2021 年青海地震的矩张量',title))
        self.assertTrue(translated_title('2021 年青海地震',title))
        self.assertTrue(translated_title('2021 年青海海啸数值模拟','Numerical simulation of the 2021 Qinghai tsunami'))
        self.assertEqual(ev.contradiction('震后海啸','Seismic seiches at Lake Biwa'),'tsunami')
        self.assertFalse(ev.contradiction('PALSAR 和 ALOS 数据','ALOS-2 PALSAR imagery'))
        self.assertFalse(ev.contradiction('ALOS-2 数据','采用ALOS-2条带模式观测'))
        self.assertEqual(ev.contradiction('ALOS卫星观测','Optical imagery'),'alos')
        self.assertEqual(ev.contradiction('ALOS 数据','Satellite imagery'),'alos')
        self.assertFalse(ev.contradiction('估计矩张量','CMT inversion'))
        self.assertTrue(ev.contradiction('双差定位','Catalogue data'))

    def test_physical_quantities_and_senses(self):
        for claim,evidence in [('3 米','3-m-long'),('1.8 km/s','1.8 km s(-1)'),('1.2 千米/秒',r'1.2 km s$^{-1}$'),
                               ('10 米宽','10-meter-wide band'),('300 km 高度，300 m/s','300-km altitude with 300 m/s')]:
            self.assertFalse(ev.contradiction(claim,evidence),claim)
        for claim,source in [('3 mm','3 km'),('3 km/s','3 m'),('3 m','3 mm'),('3 cm','3 m/s')]:
            self.assertEqual(ev.contradiction(claim,source),'units')
        for claim,source in [('左旋走滑','right-lateral fault'),('逆冲断层','normal fault'),
                             ('地面沉降','uplift'),('单侧破裂','bilateral rupture')]:
            self.assertEqual(ev.contradiction(claim,source),'sense')
        self.assertFalse(ev.contradiction('老逆冲断层，还是新正断层','Normal fault, or inversion of an old thrust?'))
        self.assertFalse(ev.contradiction('地表抬升','Subsidence and uplift'))

    def test_incomplete_output_and_prompt_scope(self):
        p=dict(title='Field survey of an earthquake in 2023',
               _abstract='We measured displacements at a fault crossing after the 6 February 2023 earthquake and mapped the surface rupture.')
        xyz='2023 年地震实地调查\n作者沿断层地表破裂带调查同震位移，逐段测量错动量，记录断裂带上的位移变化。\nField observations reveal displacements across a fault at the mapped surface rupture.'
        whole={'finish_reason':'stop','message':{'content':xyz}}
        self.assertIn('zh',close_choice(p,'new',whole))
        self.assertNotIn('zh',close_choice(p,'new',dict(whole,finish_reason='length')))
        self.assertNotIn('zh',close_choice(p,'abstract',dict(whole,finish_reason='length')))
        self.assertNotIn('translation',close_choice(p,'title',dict(whole,finish_reason='length')))
        wrong=xyz.replace('作者','2023 年 6 月 2 日作者')
        self.assertNotIn('zh',validated(p,'new',wrong))
        self.assertIn('translation',validated(p,'new',wrong))
        self.assertFalse(reusable({'zh':'反演结果显示破裂集中在浅层。','en':'We used ALOS images for the inversion.'},p))
        self.assertFalse(reusable({'zh':'只根据题名无法判断主要结论。','en':'No abstract was available for the model.'},{'title':p['title']}))
        self.assertNotIn('displacements',str(repair_prompt(p,'title')))
        self.assertIn('观测',repair_prompt(p,'abstract')[0]['content'])
