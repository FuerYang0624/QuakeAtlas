"""Preserve the paper's scales and values, even when its events share a prefix."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from notes import (audit_public_note, clean_output, consistent_subject, match_magnitudes,
                   quake_mags, restore_scales, scales, translated_title)


class BilingualMagnitudes(unittest.TestCase):
    def test_shared_scale(self):
        title = 'The Varzaghan–Ahar earthquake doublet ( M w 6.4, 6.2)'
        self.assertEqual(scales(title), {('w', 6.4), ('w', 6.2)})
        for note in ('瓦尔扎甘–阿哈尔双震（Mw 6.4 和 6.2）', '阿哈尔双震（Mw 6.4、Mw 6.2）'):
            self.assertTrue(translated_title(note, title), note)
        for note in ('双震（Mw 6.4, 6.4）', '双震 Mw 6.2 和 6.4', '双震 Mw 6.4',
                     '双震（Mw 6.4 和 Ms 6.2）', '双震 Mw 6.4、6.2 和 6.2'):
            self.assertFalse(translated_title(note, title), note)
        self.assertFalse(consistent_subject(title, '只发生了 Mw 6.4 地震。'))

    def test_shared_suffix_and_distinct_types(self):
        self.assertEqual(quake_mags('两次地震分别为 7.8 和 7.5 级'), {7.8, 7.5})
        self.assertEqual(scales('Mw6.5&6.3'), {('w', 6.5), ('w', 6.3)})
        self.assertTrue(match_magnitudes('矩震级 7.1 和面波震级 7.0', 'Mw 7.1 and Ms 7.0'))
        self.assertFalse(match_magnitudes('Mw 7.1 and Ms 7.0', 'Mw 7.1 和 7.0'))
        self.assertTrue(match_magnitudes('Mw 7.0 after an Ms 6.8 shock', 'Ms 6.8 地震后的 Mw 7.0 地震'))
        self.assertEqual(scales('theMw = 7.9 earthquake'), {('w', 7.9)})
        self.assertEqual(scales('2014 Ms. 6.5 Ludian earthquake'), {('s', 6.5)})

    def test_measurements_and_dates_are_not_earthquake_sizes(self):
        for text in ('6.2 km', '6.2 m', '6.2 秒', '6.2 Hz', '6.2%', '6.2 cm'):
            self.assertEqual(quake_mags('Mw 6.4, '+text), {6.4})
        self.assertFalse(quake_mags('20 April 2013, 4.20, 8.2 km, 5.4 seconds'))
        self.assertEqual(restore_scales('同震滑动 6.4 m', 'Mw 6.4'), '同震滑动 6.4 m')

    def test_restore_only_an_unambiguous_type_in_model_text(self):
        src = 'The Mw 6.4 and 6.2 earthquake doublet'
        self.assertEqual(restore_scales('6.4 和 6.2 级双震', src), 'Mw 6.4 和 Mw 6.2 双震')
        self.assertEqual(restore_scales('6.4 级地震', 'M6.4 earthquake'), '6.4 级地震')
        self.assertEqual(restore_scales('6.4 级地震', 'Mw6.4 and Ms6.4'), '6.4 级地震')
        self.assertEqual(restore_scales('Ms 6.4 地震', src), 'Ms 6.4 地震')
        self.assertFalse(clean_output('瓦尔扎甘双震（Mw 6.4 和 6.4）', {'title':src}, 'Qwen3-4B'))
        self.assertEqual(clean_output('里氏 6.4 级地震', {'title':'Ms 6.4 earthquake'},
                                     'Qwen3-4B')['translation'], 'Ms 6.4 地震')

    def test_local_and_body_wave_notation_and_repetition(self):
        for label in ('ML', 'mb', 'Ms', 'Mw'):
            src = {'title': f'The {label} 5.8 event'}
            self.assertEqual(clean_output('这次 5.8 级地震', src, 'Qwen3-4B')['translation'],
                             f'这次 {label} 5.8 地震')
        repeated = 'Two Mw 6.4 and 6.4 earthquakes'
        self.assertTrue(match_magnitudes(repeated, '两次 Mw 6.4 和 Mw 6.4 地震'))
        self.assertFalse(match_magnitudes(repeated, '两次 Mw 6.4 地震'))
        self.assertFalse(match_magnitudes('Magnitude 9.0 earthquake', '矩震级 9.0 地震'))
        self.assertFalse(match_magnitudes('M6.1 Italy event', '意大利 M6.1 地震，震级 M6.1'))
        self.assertTrue(match_magnitudes('【缅甸7.9级地震】缅甸曼德勒M7.9级地震', 'M7.9 Mandalay earthquake, Myanmar'))

    def test_reviewed_metadata_untouched_and_repeated_checks_stable(self):
        row = dict(model='Qwen3-4B', title='Mw 6.4 earthquake', translation='一次 6.4 级地震')
        pub = dict(row, publisherTitle=True)
        audit_public_note(pub)
        self.assertEqual(pub['translation'], '一次 6.4 级地震')
        for _ in range(2):
            audit_public_note(row)
            self.assertEqual(row['translation'], '一次 Mw 6.4 地震')
            self.assertEqual(row['title'], 'Mw 6.4 earthquake')

    def test_sensor_failure_and_geological_fault(self):
        self.assertFalse(translated_title('北部故障带的地震活动', 'Seismicity on a northern fault'))
        self.assertTrue(translated_title('地震台网传感器故障', 'Sensor faults in a seismic network'))
        self.assertTrue(consistent_subject('Early warning', '检查仪器故障。'))
