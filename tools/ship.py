"""Publish only the validated snapshot that still owns the tip of main.

A new push queues its own Pages build. Never overwrite its changes or
deploy stale files. Leave the old last-check time intact so that the next
scheduled pass retries the same coverage window.
"""
import os
import sys
import subprocess
from pathlib import Path

BRANCH = 'refs/heads/main'


def git(*args):
    return subprocess.check_output(['git', *args], text=True).strip()


def tip():
    sha, ref = git('ls-remote', '--exit-code', 'origin', BRANCH).split()
    if ref != BRANCH:
        raise RuntimeError('Unexpected remote branch')
    return sha


def current_snapshot():
    # Read-only preflight, never stage data or push without full validation.
    return tip() == git('rev-parse','HEAD')


def publish(update):
    base = git('rev-parse', 'HEAD')
    if tip() != base:
        return False
    if update and git('diff', '--cached', '--name-only'):
        import datetime
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
        git('commit', '-m', f'Update public earthquake and literature records {stamp}')
        head = git('rev-parse', 'HEAD')
        try:
            git('push', 'origin', 'HEAD:' + BRANCH)
        except subprocess.CalledProcessError:
            # A failed connection may follow a successful push. Only accept
            # it if the remote has our exact commit. Preserve real failures.
            remote = tip()
            if remote == base:
                raise
            return remote == head
        return tip() == head
    return True


if __name__ == '__main__':
    preflight = sys.argv[1:] == ['--preflight']
    if sys.argv[1:] and not preflight:
        raise ValueError('Unexpected publish arguments')
    ok = current_snapshot() if preflight else publish(os.environ['UPDATE'] == 'true')
    if not ok:
        note = ('A newer main commit superseded this snapshot. Skipping stale Pages files. '
                'The current main will be built by its own workflow. Uncommitted source '
                'checks remain due on the next refresh.')
        print('::warning::' + note)
        with Path(os.environ['GITHUB_STEP_SUMMARY']).open('a') as summary:
            print(note, file=summary)
    with Path(os.environ['GITHUB_OUTPUT']).open('a') as output:
        print(('current=' if preflight else 'publish=') + str(ok).lower(), file=output)
