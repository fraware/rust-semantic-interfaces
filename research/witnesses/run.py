#!/usr/bin/env python3
"""Run isolated Rust type-checking witnesses; no linking or execution of Rust code."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def load_cases():
    cases = json.loads((ROOT / 'cases.json').read_text(encoding='utf-8'))
    seen = set()
    for case in cases:
        ident = case['id']
        if ident in seen or not re.fullmatch(r'[a-z][a-z0-9-]*', ident):
            raise ValueError(f'Invalid or duplicate case ID: {ident}')
        seen.add(ident)
        if case['expected'] not in ('accept', 'reject'):
            raise ValueError(f'Invalid expectation: {ident}')
        if case['expected'] == 'reject' and not (case.get('code') or case.get('message_contains')):
            raise ValueError(f'Missing diagnostic discriminator: {ident}')
        if '\n' in case['probe']:
            raise ValueError(f'Probe must occupy a single line: {ident}')
    return cases


def source(case, control=False):
    lines = ['#![allow(dead_code, unused_imports)]', case['setup'],
             case.get('wrapper', 'fn check()') + ' {']
    prefix = '\n'.join(lines) + '\n'
    return prefix + ('    // control: no obligation\n' if control else '    ' + case['probe'] + '\n') + '}\n', prefix.count('\n') + 1


def diagnostics(stderr):
    out = []
    for line in stderr.splitlines():
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(item, dict) and item.get('level') == 'error':
            out.append(item)
    return out


def classify(returncode, stderr, path, line, case, control=False):
    errors = diagnostics(stderr)
    if returncode < 0 or 'internal compiler error' in stderr.lower():
        return 'infrastructure_error'
    expected = 'accept' if control else case['expected']
    if expected == 'accept':
        return 'pass' if returncode == 0 and not errors else 'unexpected_rejection'
    if returncode == 0:
        return 'unexpected_acceptance'
    if returncode != 1:
        return 'infrastructure_error'
    # Ignore rustc's final summary, but reject unrelated substantive errors.
    substantive = [e for e in errors if not (not e.get('spans') and not e.get('code')
                   and re.fullmatch(r'aborting due to \d+ previous errors?(?:; \d+ warnings? emitted)?', e.get('message', '')))]
    if not substantive:
        return 'unclassified_rejection'
    for e in substantive:
        code = (e.get('code') or {}).get('code')
        if case.get('code') and code != case['code']:
            return 'wrong_diagnostic'
        if case.get('message_contains') and case['message_contains'].lower() not in e.get('message', '').lower():
            return 'wrong_diagnostic'
        if not any(s.get('is_primary') and Path(s.get('file_name', '')).name == path.name
                   and s.get('line_start', 0) <= line <= s.get('line_end', -1)
                   for s in e.get('spans', [])):
            return 'wrong_location'
    return 'pass'


def run(rustc, case, work, timeout, control=False):
    label = 'control' if control else 'probe'
    path = work / f"{case['id']}-{label}.rs"
    text, line = source(case, control)
    path.write_text(text, encoding='utf-8')
    args = [rustc, '--edition=2021', '--crate-name', 'witness', '--crate-type=lib',
            '--emit=metadata', '--error-format=json', '-o', str(work / 'witness.rmeta'), str(path)]
    record = {'label': label, 'source_sha256': hashlib.sha256(text.encode()).hexdigest(), 'probe_line': line}
    try:
        proc = subprocess.run(args, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
        record.update(returncode=proc.returncode, stderr=proc.stderr, stdout=proc.stdout,
                      status=classify(proc.returncode, proc.stderr, path, line, case, control))
    except (OSError, subprocess.TimeoutExpired) as exc:
        record.update(status='infrastructure_error', error=str(exc))
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rustc', default='rustc', help='Path to an installed rustc or rustup proxy')
    parser.add_argument('--expect-commit', help='Required commit hash or prefix for a pinned run')
    parser.add_argument('--timeout', type=float, default=30)
    parser.add_argument('--out', type=Path, default=Path('results.json'))
    parser.add_argument('--emit-only', type=Path, help='Generate all fixtures without invoking rustc')
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error('--timeout must be positive')
    if args.expect_commit and not re.fullmatch(r'[0-9a-f]{7,40}', args.expect_commit):
        parser.error('--expect-commit must be a 7–40 digit lowercase hexadecimal hash or prefix')
    cases = load_cases()
    if args.emit_only:
        args.emit_only.mkdir(parents=True, exist_ok=True)
        for c in cases:
            for control in (True, False):
                label = 'control' if control else 'probe'
                (args.emit_only / f"{c['id']}-{label}.rs").write_text(source(c, control)[0], encoding='utf-8')
        print(f'Generated {2*len(cases)} fixtures; no compiler invoked.')
        return 0
    report = {'schema': 1, 'manifest_sha256': hashlib.sha256((ROOT/'cases.json').read_bytes()).hexdigest(),
              'expected_commit': args.expect_commit, 'cases': [], 'status': 'blocked'}
    def save():
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    rustc = shutil.which(args.rustc)
    if not rustc:
        report['blocker'] = 'rustc not found'; save(); print(report['blocker'], file=sys.stderr); return 2
    try:
        version = subprocess.run([rustc, '-vV'], capture_output=True, text=True, check=True, timeout=args.timeout).stdout
    except (OSError, subprocess.SubprocessError) as exc:
        report['blocker'] = str(exc); save(); return 2
    report['compiler_version'] = version
    commit = re.search(r'^commit-hash: (\S+)$', version, re.M)
    if args.expect_commit and (not commit or not commit.group(1).startswith(args.expect_commit)):
        report['blocker'] = 'Compiler commit does not match requested pin'; save(); return 2
    with tempfile.TemporaryDirectory(prefix='rust-witness-') as td:
        for case in cases:
            work = Path(td) / case['id']; work.mkdir()
            control = run(rustc, case, work, args.timeout, True)
            result = {'id': case['id'], 'family': case['family'], 'scope': case.get('scope', 'ground-trait'),
                      'expected': case['expected'], 'control': control}
            if control['status'] == 'pass':
                result['probe'] = run(rustc, case, work, args.timeout)
                result['status'] = result['probe']['status']
            else:
                result['status'] = 'control_failed'
            report['cases'].append(result)
    passed = sum(c['status'] == 'pass' for c in report['cases'])
    report.update(status='pass' if passed == len(cases) else 'fail', passed=passed, total=len(cases))
    save(); print(f'{passed}/{len(cases)} witness pairs passed; report: {args.out}')
    return 0 if report['status'] == 'pass' else 1


if __name__ == '__main__':
    sys.exit(main())
