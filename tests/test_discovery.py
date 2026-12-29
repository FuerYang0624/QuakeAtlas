"""Offline checks for title identity, public indicators and client-side ordering."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from journal_metrics import Index, ISSN, UPSTREAM, key, lookup


def row(title, code, edition='2025'):
    return {
        'Journal': title, 'ISSN': code, '年份': edition, '大类分区': '2 [28/80]',
        '大类': '地球科学', 'IF(2025)': '3.2',
        **{f'Category_{i}': {1: 'Earth', 2: 'Oceans'}.get(i, '') for i in range(1, 7)},
        **{f'IF Quartile(2025)_{i}': {1: 'Q3', 2: 'Q1'}.get(i, '') for i in range(1, 7)}
    }


class Journals(unittest.TestCase):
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

    def test_versioned_snapshot(self):
        folder = ROOT / 'site' / 'metrics'
        data = json.loads((folder / 'journals.json').read_text())
        self.assertEqual(data['source'], UPSTREAM)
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
