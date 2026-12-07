"""Regression checks for stale or tampered submission evidence."""
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def evidence_project(tmp_path):
    for name in ('src', 'examples', 'tools'):
        shutil.copytree(ROOT / name, tmp_path / name, ignore=shutil.ignore_patterns('__pycache__'))
    for name in ('scripts', 'reports'):
        (tmp_path / name).mkdir()
    shutil.copyfile(ROOT / 'scripts/check_evidence.py', tmp_path / 'scripts/check_evidence.py')
    shutil.copyfile(ROOT / 'reports/status.json', tmp_path / 'reports/status.json')
    return tmp_path


def check(root, *args):
    return subprocess.run([sys.executable, str(root / 'scripts/check_evidence.py'), *map(str,args)],
                          capture_output=True, text=True)


def test_unchanged_evidence_passes_without_claiming_archive_checked(evidence_project):
    done = check(evidence_project)
    assert done.returncode == 0, done.stderr
    report = json.loads(done.stdout)
    assert report['passed'] and len(report['rtl']) == 5 and len(report['firmware']) == 9
    assert report['archive']['checked'] is False


def test_changed_rtl_is_rejected(evidence_project):
    with (evidence_project / 'src/weave_engine.v').open('a') as stream:
        stream.write('\n// Deliberate identity mismatch for this regression only.\n')
    done = check(evidence_project)
    assert done.returncode == 1
    assert 'weave_engine.v' in '\n'.join(json.loads(done.stdout)['errors'])


def test_changed_firmware_is_rejected(evidence_project):
    (evidence_project / 'examples/uart_tx.hex').write_text('00000000\n')
    done = check(evidence_project)
    assert done.returncode == 1
    assert 'uart_tx.wv' in '\n'.join(json.loads(done.stdout)['errors'])


def test_wrong_layout_archive_is_rejected(evidence_project):
    archive = evidence_project / 'wrong-submission.zip'
    with zipfile.ZipFile(archive, 'w') as package:
        package.writestr('tt_submission/tt_um_weave.gds', b'wrong layout')
    done = check(evidence_project, '--archive', archive)
    assert done.returncode == 1
    report = json.loads(done.stdout)
    assert not report['archive']['matches'] and not report['archive']['gds_matches']
