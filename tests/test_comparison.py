"""Verify that grouped papers, not all matching records, contribute to both charts."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from build import comparison_index


class Comparison(unittest.TestCase):
    def test_unique_pairs_tags_and_standalone_preprints(self):
        same = dict(events=[9, 1, 9, 4], tags=['bp', 'bp', 'tsunami'])
        rows = [
            dict(kind='article', versions=[dict(kind='preprint')], **same),
            dict(kind='preprint', events=[9, 4], tags=['geodesy']),
            dict(kind='article', events=[1], tags=['tsunami']),
            *(dict(kind=k, **same) for k in ('conference', 'report', 'data')),
        ]
        index = comparison_index(rows, 'version')
        self.assertEqual(index['revision'], 'version')
        self.assertEqual(index['topics'][1], dict(bp=1, tsunami=2))
        self.assertEqual(index['topics'][9], dict(bp=1, tsunami=1, geodesy=1))
        self.assertEqual(index['shared'], {'1-4': 1, '1-9': 1, '4-9': 2})
    def test_empty(self):
        self.assertEqual(comparison_index([], 'r'), dict(revision='r', topics={}, shared={}))
