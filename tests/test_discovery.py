"""Offline checks for title identity, public indicators and client-side ordering."""
from pathlib import Path
import csv
import io
import json
import tempfile
from unittest.mock import patch
import shutil
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import journal_metrics as metrics_tool
from journal_metrics import Index, ISSN, UPSTREAM, key, lookup


def row(title, code, edition='2025'):
    return {
        'Journal': title, 'ISSN': code, '年份': edition, '大类分区': '2 [28/80]',
        '大类': '地球科学', 'IF(2025)': '3.2',
        **{f'Category_{i}': {1: 'Earth', 2: 'Oceans'}.get(i, '') for i in range(1, 7)},
        **{f'IF Quartile(2025)_{i}': {1: 'Q3', 2: 'Q1'}.get(i, '') for i in range(1, 7)}
    }


class Journals(unittest.TestCase):
    def test_baqing_uses_chinese_edition_and_does_not_rate_the_old_english_title(self):
        name = 'Chinese Science Bulletin'
        def edition(doi, title=name, kind='article'):
            return metrics_tool.display_journal(dict(id=doi, kind=kind, journal=title))

        self.assertEqual(edition('10.1360/csb-2026-1675'), metrics_tool.CSB_ZH)
        self.assertEqual(edition('10.1360/tb-2020-0089'), metrics_tool.CSB_ZH)
        self.assertEqual(edition('10.1007/s11434-013-5998-5'), metrics_tool.CSB_OLD)
        self.assertEqual(edition('10.1360/unknown'), name)
        self.assertEqual(edition('10.1360/csb-2026-1675', 'Science Bulletin'), 'Science Bulletin')
        self.assertEqual(edition('10.1360/csb-2026-1675', kind='report'), name)
        data = json.loads((ROOT / 'site/metrics/journals.json').read_text())
        zh = data['journals'][key(metrics_tool.CSB_ZH)]
        self.assertIn('0023-074X', zh['issn'])
        self.assertEqual((zh['cas'], zh['jcr']['MULTIDISCIPLINARY SCIENCES'], zh['if']), (1, 3, '1.2'))
        self.assertNotIn(key(metrics_tool.CSB_OLD), data['journals'])
        self.assertNotIn(key(name), data['journals'])

    def test_match_specific_edition_by_serial_number(self):
        cas = Index([row('Old Name', '1234-5678')], ['ISSN'])
        jcr = Index([row('New Name', '1234-5678')], ['ISSN'])
        match = lookup('new name', None, cas, jcr)
        self.assertEqual(match['cas'], 2)
        self.assertEqual(match['if'], '3.2')
        self.assertEqual(match['jcr'], {'Oceans': 1, 'Earth': 3})
        self.assertIsNone(lookup('new name', {'0123-4567'}, cas, jcr))
        self.assertIsNone(lookup('new name supplement', None, cas, jcr))

    def test_ambiguous_and_conflicting_names(self):
        rows = [row('A & B', '1234-5678'), row('A and B', '1111-2222')]
        ambiguous = Index(rows, ['ISSN'])
        self.assertEqual(key('Ａ， and–B'), 'a and b')
        self.assertIsNone(lookup(key('A & B'), None, ambiguous, ambiguous))
        self.assertEqual(lookup('a and b', {'1111-2222'}, ambiguous, ambiguous)['issn'], ['1111-2222'])
        self.assertIsNone(lookup('a and b', None, Index(rows[:1], ['ISSN']), Index(rows[1:], ['ISSN'])))

    def test_reject_misdated_tiers_and_suppressed_values(self):
        suppressed = row('Example', '1111-2222', '2024')
        suppressed.update({'IF(2025)': 'N/A', 'IF Quartile(2025)_1': '–', 'IF Quartile(2025)_2': ''})
        index = Index([suppressed], ['ISSN'])
        self.assertIsNone(lookup('example', None, index, index))
        suppressed['IF(2025)'] = '<0.1'
        self.assertEqual(lookup('example', None, index, index), {'issn': ['1111-2222'], 'if': '<0.1'})

    def test_inventory_is_stable_for_reordered_titles_and_new_articles(self):
        key_for = metrics_tool.catalogue_key
        known = {'A': {'1111-2222', '3333-4444'}}
        before = key_for(known, {'B': 9, 'A': 1})
        self.assertEqual(before, key_for(known, {'A': 19, 'B': 7}))
        self.assertNotEqual(before, key_for(known, {'A': 1, 'B': 3, 'C': 1}))
        self.assertNotEqual(before, key_for({'A': {'1111-2222'}}, {'A': 1, 'B': 9}))

    def test_unchanged_list_stays_offline_even_without_source_cache(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp)
            data = dict(source=UPSTREAM, catalogue=metrics_tool.catalogue_key({}, {'new title': 1}))
            (dest / 'journals.json').write_text(json.dumps(data))
            with patch.object(metrics_tool, 'DEST', dest), \
                 patch.object(metrics_tool, 'inventory', return_value=({}, {'new title': 40})), \
                 patch.object(metrics_tool, 'files') as read:
                self.assertFalse(metrics_tool.generate(dest / 'unused', if_needed=True))
                read.assert_not_called()
                self.assertFalse((dest / 'unused').exists())

    def test_source_failure_or_unchecked_bytes_keep_the_previous_snapshot(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp)
            before = json.dumps(dict(catalogue='old', source=UPSTREAM))
            target = dest / 'journals.json'
            target.write_text(before)
            with patch.object(metrics_tool, 'DEST', dest), \
                 patch.object(metrics_tool, 'inventory', return_value=({}, {'new title': 1})), \
                 patch.object(metrics_tool, 'urlopen', side_effect=TimeoutError):
                with self.assertRaises(TimeoutError):
                    metrics_tool.generate(dest, if_needed=True)
                self.assertEqual(target.read_text(), before)
                (dest / 'CAS.csv').write_bytes(b'wrong release')
                with self.assertRaisesRegex(ValueError, 'Unexpected bytes'):
                    metrics_tool.generate(dest, if_needed=True)
                self.assertEqual(target.read_text(), before)

    def test_new_title_added_once_and_unlisted_titles_remain_unrated(self):
        def table(records):
            stream = io.StringIO()
            output = csv.DictWriter(stream, fieldnames=list(records[0]))
            output.writeheader()
            output.writerows(records)
            return stream.getvalue()

        examples = [row('Geophysical Research Letters', '0094-8276'), row('New Title', '1234-5678')]
        raw = {
            'LICENSE': 'Example',
            'CAS.csv': table([{**r, 'ISSN/EISSN': r['ISSN']} for r in examples]),
            'JCR.csv': table([{**r, 'EISSN': ''} for r in examples])
        }
        inventory = ({}, {'geophysical research letters': 3, 'new title': 2, 'unrated': 1})
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp)
            (dest / 'LICENSE.txt').write_text(raw['LICENSE'])
            with patch.object(metrics_tool, 'DEST', dest), \
                 patch.object(metrics_tool, 'inventory', return_value=inventory), \
                 patch.object(metrics_tool, 'files', return_value=raw) as read:
                self.assertTrue(metrics_tool.generate(dest, if_needed=True))
                result = json.loads((dest / 'journals.json').read_text())
                self.assertEqual(result['journals']['new title']['if'], '3.2')
                self.assertNotIn('unrated', result['journals'])
                self.assertFalse(metrics_tool.generate(dest, if_needed=True))
                read.assert_called_once()

    def test_versioned_snapshot(self):
        folder = ROOT / 'site' / 'metrics'
        data = json.loads((folder / 'journals.json').read_text())
        self.assertEqual(data['source'], UPSTREAM)
        self.assertRegex(data['catalogue'], r'^[a-f0-9]{20}$')
        self.assertEqual(data['license'], 'GPL-3.0')
        self.assertIn('GNU GENERAL PUBLIC LICENSE', (folder / 'LICENSE.txt').read_text())
        self.assertEqual((data['casYear'], data['jcrYear']), (2025, 2025))
        for title, metrics in data['journals'].items():
            self.assertEqual(title, key(title))
            self.assertTrue(metrics['issn'])
            self.assertTrue(all(ISSN.fullmatch(number) for number in metrics['issn']))
            if 'cas' in metrics:
                self.assertIn(metrics['cas'], range(1, 5))
                self.assertTrue(metrics['area'])
            if 'if' in metrics:
                self.assertRegex(metrics['if'], r'^(?:<0\.1|\d+(?:\.\d+)?)$')
            if 'jcr' in metrics:
                self.assertTrue(metrics['jcr'])
                self.assertTrue(all(q in range(1, 5) for q in metrics['jcr'].values()))
        grl = data['journals']['geophysical research letters']
        self.assertIn('0094-8276', grl['issn'])
        self.assertEqual((grl['cas'], min(grl['jcr'].values()), float(grl['if'])), (2, 1, 5.0))

    @unittest.skipUnless(shutil.which('node'), 'Node.js is required for browser logic tests')
    def test_browser_rules(self):
        for filename in ('app.js', 'journals.js', 'discovery.js', 'globe.js', 'imaging.js'):
            subprocess.run(['node', '--check', 'site/' + filename], cwd=ROOT, check=True)
        subprocess.run(['node', '--test', 'tests/discovery.test.cjs'], cwd=ROOT, check=True)


if __name__ == '__main__':
    unittest.main()
