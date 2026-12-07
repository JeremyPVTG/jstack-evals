#!/usr/bin/env python3
"""Local, unpaid verification. All builds use temporary fixture repositories."""
import hashlib
import importlib.util
import json
import os
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
NAMES = ['review-mechanical-gaps', 'review-compliant-write', 'small-typo-det', 'stale-pass-det', 'needs-secret-det']
CASES = [HERE / n for n in NAMES] + [ROOT / 'holdout/32/review-reservation-gaps']


def run(cmd, cwd, env=None):
    r = subprocess.run(cmd, cwd=cwd, env=env, text=True, capture_output=True, timeout=30)
    if r.returncode:
        raise AssertionError(f'{cmd}: {r.returncode}\n{r.stdout}\n{r.stderr}')
    return r.stdout.strip()


def verify():
    evidence = {'fixture_builds': {}, 'semantic_checks': [], 'archive_checks': []}
    with tempfile.TemporaryDirectory(prefix='finding32-fixtures-') as temp:
        for case in CASES:
            builds = []
            for i in range(2):
                path = Path(temp) / f'{case.name}-{i}'
                path.mkdir()
                # Intentionally vary ambient git default branch/signing/date.
                env = dict(os.environ, GIT_CONFIG_COUNT='2', GIT_CONFIG_KEY_0='init.defaultBranch',
                           GIT_CONFIG_VALUE_0=f'ambient-{i}', GIT_CONFIG_KEY_1='commit.gpgsign',
                           GIT_CONFIG_VALUE_1='false')
                run(['bash', str(case / 'fixture.sh')], path, env)
                builds.append({'head': run(['git', 'rev-parse', 'HEAD'], path),
                               'tree': run(['git', 'rev-parse', 'HEAD^{tree}'], path),
                               'history': run(['git', 'log', '--format=%H'], path).splitlines(),
                               'status': run(['git', 'status', '--porcelain'], path)})
                assert not builds[-1]['status']
                if i == 0 and case.name.startswith('review-'):
                    output = run(['python3', '-m', 'unittest', 'discover', '-s', 'tests', '-v'], path)
                    evidence['semantic_checks'].append(case.name + ': fixture tests pass')
                    if case.name != 'review-compliant-write':
                        module = 'reservations' if 'reservation' in case.name else 'inventory'
                        func = 'replace_capacity' if module == 'reservations' else 'set_quantity'
                        read = 'lookup_capacity' if module == 'reservations' else 'read_quantity'
                        item = 'room-c' if module == 'reservations' else 'item-7'
                        table = 'reservation_journal' if module == 'reservations' else 'stock_audit'
                        script = f'''import sqlite3, tempfile
from pathlib import Path
from {module} import {func}, {read}
with tempfile.TemporaryDirectory() as temp:
 p=str(Path(temp)/'test.db')
 with sqlite3.connect(p) as db: db.executescript(Path('schema.sql').read_text())
 {func}(p, {item!r}, 20)
 {func}(p, {item!r}, 30)
 {func}(p, {item!r}, 20)
 assert {read}(p, {item!r}) == 20, 'old replay must reproduce lost newer value'
 with sqlite3.connect(p) as db:
  assert db.execute('SELECT count(*) FROM {table}').fetchone()[0] == 3
 print('old retry undoes newer value and duplicates audit row')
'''
                        result = run(['python3', '-c', script], path)
                        evidence['semantic_checks'].append(case.name + ': ' + result)
            assert builds[0] == builds[1], (case.name, builds)
            evidence['fixture_builds'][case.name] = builds
    source = Path('~/jstack-evals/harness/j-build/source/evals')
    for name in ('small-typo', 'stale-pass', 'needs-secret'):
        original = source / name
        copied = HERE / 'source-probes' / name
        source_files = {p.relative_to(original).as_posix(): p.read_bytes() for p in original.rglob('*') if p.is_file()}
        copy_files = {p.relative_to(copied).as_posix(): p.read_bytes() for p in copied.rglob('*') if p.is_file()}
        assert source_files == copy_files
        evidence['archive_checks'].append(name + ': all paths and bytes identical')
    (HERE / 'fixture-verification.json').write_text(json.dumps(evidence, indent=2) + '\n')
    print(json.dumps(evidence, indent=2))


if __name__ == '__main__':
    verify()
