"""Cooperative cutover: only stop between symbols, never mid-receipt."""
import json
import os
import subprocess


def check_current():
    digest = os.getenv('MARKET_DIGEST')
    if not digest:  # legacy/local callers without the new workflow
        return
    repo, tag = os.environ['GITHUB_REPOSITORY'], os.environ['RELEASE_TAG']
    release = json.loads(subprocess.check_output(
        ['gh', 'api', f'repos/{repo}/releases/latest'], timeout=45))
    if release['tag_name'] != tag:
        print('Superseded:', tag, 'stopped at a safe boundary; saved receipts retained.', flush=True)
        raise SystemExit(75)
    assets = [a['digest'] for a in release['assets']
              if a['name'] == 'BoorsData.rar' and a['state'] == 'uploaded']
    if assets != [digest]:
        raise RuntimeError('Release content changed; delivery blocked.')
