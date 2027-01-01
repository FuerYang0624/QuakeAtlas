"""Real isolated git pushes plus failures at the check/push boundary."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import ship


class Publish(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(area.name)
        ship.git('init', '-q', '--bare', '-b', 'main', 'remote.git')
        Path('test').mkdir()
        os.chdir('test')
        ship.git('init', '-q', '-b', 'main')
        ship.git('config', 'user.name', 'Test')
        ship.git('config', 'user.email', 'test@example.org')
        ship.git('config', 'commit.gpgsign', 'false')
        ship.git('config', 'core.hooksPath', '/dev/null')
        ship.git('remote', 'add', 'origin', '../remote.git')
        ship.git('commit', '--allow-empty', '-m', 'base')
        ship.git('push', '-q', 'origin', 'main')
        self.base = ship.tip()
        Path('status').write_text('run')
        Path('private').write_text('excluded')
        ship.git('add', 'status')

    def test_preflight_is_read_only_for_both_tips(self):
        self.assertTrue(ship.current_snapshot())
        with patch.object(ship,'tip',return_value='new'):
            self.assertFalse(ship.current_snapshot())
        self.assertEqual(ship.git('rev-parse','HEAD'),self.base)
        self.assertEqual(ship.tip(),self.base)
        self.assertEqual(ship.git('diff','--cached','--name-only'),'status')

    def test_metadata_only(self):
        self.assertTrue(ship.publish(False))
        self.assertEqual(ship.tip(), self.base)
        self.assertTrue(ship.publish(True))
        sha = ship.tip()
        self.assertNotEqual(sha, self.base)
        self.assertEqual(ship.git('ls-tree', '--name-only', sha), 'status')
        self.assertTrue(ship.publish(True))
        self.assertEqual(ship.tip(), sha)

    def test_new_main_before_commit(self):
        with patch.object(ship, 'tip', return_value='new'):
            self.assertFalse(ship.publish(True))
            self.assertFalse(ship.publish(False))
        self.assertEqual(ship.git('rev-parse', 'HEAD'), self.base)

    def test_failed_push_when_tip_moved(self):
        with patch.object(ship, 'tip', side_effect=[self.base, 'new']), \
                patch.object(ship, 'git', wraps=ship.git) as git:
            git.side_effect = self.push_failure
            self.assertFalse(ship.publish(True))

    def test_unrelated_error_visible(self):
        with patch.object(ship, 'git', side_effect=self.push_failure):
            with self.assertRaises(subprocess.CalledProcessError):
                ship.publish(True)

    normal_git = staticmethod(ship.git)

    def push_failure(self, *args):
        if args[0] == 'push':
            raise subprocess.CalledProcessError(1, args)
        return self.normal_git(*args)
