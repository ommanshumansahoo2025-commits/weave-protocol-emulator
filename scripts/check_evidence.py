"""Check recorded source/firmware/archive identity; this is not fresh ASIC sign-off."""
import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from weave import assemble


def digest(stream):
    result = hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b''):
        result.update(block)
    return result.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, help='Optional original tt_submission ZIP')
    parser.add_argument('--report', type=Path, help='Also save the JSON result')
    args = parser.parse_args()
    recorded = json.loads((ROOT / 'reports/status.json').read_text())
    result = {'scope': 'Recorded evidence identity, not new hardening or sign-off',
              'rtl': {}, 'firmware': {}, 'errors': []}
    for name, expected in recorded['rtl_sha256'].items():
        path = ROOT / 'src' / name
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        result['rtl'][name] = {'sha256': actual, 'matches': actual == expected}
        if actual != expected:
            result['errors'].append(f'{name}: RTL differs from recorded hardened source')
    for source in sorted((ROOT / 'examples').glob('*.wv')):
        generated = ''.join(f'{word:08x}\n' for word in assemble(source.read_text()))
        matches = generated == source.with_suffix('.hex').read_text()
        result['firmware'][source.name] = {'matches': matches}
        if not matches:
            result['errors'].append(f'{source.name}: assembled image differs from checked-in hex')
    if not result['firmware']:
        result['errors'].append('No example firmware found')
    if args.archive:
        with args.archive.open('rb') as stream:
            actual = digest(stream)
        archive = {'sha256': actual,
                   'matches': actual == recorded['asic']['submission_archive_sha256']}
        if not archive['matches']:
            result['errors'].append('Submission ZIP differs from recorded archive')
        with zipfile.ZipFile(args.archive) as package:
            bad_member = package.testzip()
            archive['corrupt_member'] = bad_member
            if bad_member:
                result['errors'].append(f'Corrupt ZIP member: {bad_member}')
            with package.open('tt_submission/tt_um_weave.gds') as stream:
                layout_hash = digest(stream)
            archive['gds_sha256'] = layout_hash
            archive['gds_matches'] = layout_hash == recorded['asic']['gds_sha256']
            if not archive['gds_matches']:
                result['errors'].append('GDS differs from recorded layout')
        result['archive'] = archive
    else:
        result['archive'] = {'checked': False, 'reason': 'No --archive supplied'}
    result['passed'] = not result['errors']
    output = json.dumps(result, indent=2) + '\n'
    print(output, end='')
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(output)
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as error:
        print(f'Evidence check failed: {error}', file=sys.stderr)
        raise SystemExit(1)
