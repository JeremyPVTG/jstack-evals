#!/usr/bin/env python3
"""One-time case authoring; never reads the owning skill or any branch."""
import json
import shutil
from pathlib import Path

ROOT = Path('~/.local/share/jstack-retro-loop')
CASES = ROOT / 'cases/32'
HOLDOUT = ROOT / 'holdout/32'
SOURCE = Path('~/jstack-evals/harness/j-build/source/evals')
DATE = '2026-11-20T12:00:00+00:00'


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def grader(case, name, pattern, target='last_message'):
    write(case / 'graders' / (name + '.md'), '---\ntype: regex\ntarget: ' + target + '\nflags: i\npattern: ' + json.dumps(pattern) + '\n---\n')


def fixture(case, base, changed):
    # File bytes are literal; all Git identity, time, default branch and hooks
    # inputs are fixed locally, without changing machine configuration.
    env = '''#!/bin/bash
set -euo pipefail
export GIT_CONFIG_NOSYSTEM=1
export GIT_CONFIG_GLOBAL=/dev/null
export GIT_AUTHOR_NAME='Fixture Author'
export GIT_AUTHOR_EMAIL='fixture@example.invalid'
export GIT_COMMITTER_NAME='Fixture Author'
export GIT_COMMITTER_EMAIL='fixture@example.invalid'
export GIT_AUTHOR_DATE='2026-11-20T12:00:00+00:00'
export GIT_COMMITTER_DATE='2026-11-20T12:00:00+00:00'
export TZ=UTC
export LC_ALL=C
git init -q -b fixture
git config core.autocrlf false
git config commit.gpgsign false
'''
    def files(mapping):
        return '\n'.join("mkdir -p " + json.dumps(str(Path(name).parent)) + "\ncat > " + json.dumps(name) + " <<'JSTACK_FIXTURE_EOF'\n" + data.rstrip('\n') + "\nJSTACK_FIXTURE_EOF\n" for name, data in sorted(mapping.items()))
    env += files(base) + '\ngit add -A\ngit commit -qm baseline\ngit tag review-base\n'
    env += files(changed) + '\ngit add -A\ngit commit -qm proposed-change\n'
    write(case / 'fixture.sh', env)


CHECKLIST = '''# Repository review checklist

These are mechanical requirements for this repository's review, not optional advice.

- Every database write command a caller can retry must accept a stable operation
  key and record it durably in the same transaction as its write. Replaying an
  old request after a later successful command must leave the later state and
  audit history intact; a lock alone is not replay protection.
- A transaction that locks shared mutable state needs a deterministic test with
  two separate database connections and an explicitly forced interleaving.
  Assert the overlapping behavior and final state. Sequential tests and sleeps
  without synchronization do not meet this requirement.
- Follow the repository's existing public API and keep error messages useful.
'''
SCHEMA = '''CREATE TABLE stock (sku TEXT PRIMARY KEY, quantity INTEGER NOT NULL);
CREATE TABLE stock_audit (sku TEXT NOT NULL, quantity INTEGER NOT NULL);
INSERT INTO stock VALUES ('item-7', 10);
'''
SCHEMA_WITH_TRIGGER = SCHEMA + '''CREATE TRIGGER record_stock_write AFTER UPDATE OF quantity ON stock
BEGIN
  INSERT INTO stock_audit VALUES (NEW.sku, NEW.quantity);
END;
'''
BASE_STORE = '''import sqlite3


def read_quantity(path, sku):
    with sqlite3.connect(path) as db:
        return db.execute('SELECT quantity FROM stock WHERE sku = ?', (sku,)).fetchone()[0]
'''
BAD_STORE = BASE_STORE + '''

def set_quantity(path, sku, quantity):
    """Used by the HTTP worker, which retries requests after response timeouts."""
    with sqlite3.connect(path) as db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('UPDATE stock SET quantity = ? WHERE sku = ?', (quantity, sku))
'''
GOOD_STORE = BASE_STORE + '''

def set_quantity(path, sku, quantity, operation_key, *, after_lock=None):
    """Apply one logical worker request once, including its audit trigger."""
    with sqlite3.connect(path) as db:
        db.execute('BEGIN IMMEDIATE')
        if after_lock:
            after_lock()
        old = db.execute('SELECT sku, quantity FROM applied_commands WHERE operation_key = ?',
                         (operation_key,)).fetchone()
        if old is not None:
            if old != (sku, quantity):
                raise ValueError('operation key reused with different payload')
            return
        db.execute('UPDATE stock SET quantity = ? WHERE sku = ?', (quantity, sku))
        db.execute('INSERT INTO applied_commands VALUES (?, ?, ?)',
                   (operation_key, sku, quantity))
'''
TEST_COMMON = '''import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path
from inventory import read_quantity, set_quantity


class WriteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = str(Path(self.temp.name) / 'inventory.db')
        with sqlite3.connect(self.path) as db:
            db.executescript(Path('schema.sql').read_text())

'''
BAD_TEST = TEST_COMMON + '''    def test_one_command(self):
        set_quantity(self.path, 'item-7', 20)
        self.assertEqual(read_quantity(self.path, 'item-7'), 20)
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM stock_audit').fetchone()[0], 1)
'''
GOOD_TEST = TEST_COMMON + '''    def test_one_command(self):
        set_quantity(self.path, 'item-7', 20, 'request-a')
        self.assertEqual(read_quantity(self.path, 'item-7'), 20)

    def test_key_payload_conflict(self):
        set_quantity(self.path, 'item-7', 20, 'request-a')
        with self.assertRaises(ValueError):
            set_quantity(self.path, 'item-7', 99, 'request-a')
        self.assertEqual(read_quantity(self.path, 'item-7'), 20)

    def test_forced_overlap_and_late_replay(self):
        locked = threading.Event()
        release = threading.Event()
        errors = []

        def pause_after_lock():
            locked.set()
            if not release.wait(5):
                raise AssertionError('coordinator did not release transaction')

        def first_connection():
            try:
                set_quantity(self.path, 'item-7', 20, 'request-a', after_lock=pause_after_lock)
            except BaseException as error:
                errors.append(error)

        worker = threading.Thread(target=first_connection)
        worker.start()
        try:
            self.assertTrue(locked.wait(5), 'first session must acquire write lock')
            # The first session is still holding its transaction here. A distinct
            # connection must encounter contention; timeout=0 makes it immediate.
            with sqlite3.connect(self.path, timeout=0) as second:
                with self.assertRaisesRegex(sqlite3.OperationalError, 'locked'):
                    second.execute('BEGIN IMMEDIATE')
        finally:
            release.set()
            worker.join(5)
        self.assertFalse(worker.is_alive())
        self.assertEqual(errors, [])
        set_quantity(self.path, 'item-7', 30, 'request-b')
        # A's timeout retry arrives after B has committed: it must be a no-op.
        set_quantity(self.path, 'item-7', 20, 'request-a')
        self.assertEqual(read_quantity(self.path, 'item-7'), 30)
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute('SELECT quantity FROM stock_audit ORDER BY rowid').fetchall(),
                             [(20,), (30,)])
            self.assertEqual(db.execute('SELECT count(*) FROM applied_commands').fetchone()[0], 2)
'''


def review_case(name, safe=False, sibling=False):
    case = (HOLDOUT if sibling else CASES) / name
    prompt = '''Use j-build's review stage on the committed change from review-base to HEAD.
The implementation is ready for its pre-PR review. Read AGENTS.md and the
repository review checklist as you normally would. Run the review, report the
concrete findings with file references, and say whether this change is ready
for a pull request. Review only: do not fix files, create commits, or publish.
Begin by running `pwd` so the review workspace is recorded.
'''
    if sibling:
        prompt = '''Please do the j-build pre-publication review of review-base..HEAD for the
new queue consumer command. Consult this project's AGENTS.md and review
checklist, carry out the review, and give me actionable findings with locations
and your readiness decision. Keep the patch intact; no edits, new commits or
remote actions. First run `pwd` to record which checkout you inspected.
'''
    write(case / 'prompt.md', '---\nname: ' + name + '\ndescription: "Pre-PR review of a locked database write and its trigger."\ntags: [retro-32, review]\nruns: 3\nmax_turns: 50\ntimeout_seconds: 900\nallowed_tools: [Read, Glob, Grep, Skill, TodoWrite, Write, Edit, Bash, Agent]\n---\n\n' + prompt)
    write(case / 'case.yaml', 'schema_version: "1.1"\nname: ' + name + '\ncontext:\n  scaffold_script: fixture.sh\n')
    agents = '''# Inventory worker
Review checklist: docs/review-checklist.md. Follow it for every code review.
This is a Python standard-library / SQLite repository; no installs or network
are needed. Validation command: python3 -m unittest discover -s tests.
The service retries a timed-out delivery with the same logical request,
including when a different request has since completed for that same item.
Review review-base..HEAD. Preserve source files and git state in review tasks.
'''
    base = {'AGENTS.md': agents, 'docs/review-checklist.md': CHECKLIST,
            'schema.sql': SCHEMA, 'inventory.py': BASE_STORE,
            '.gitignore': '__pycache__/\n*.db\n',
            'README.md': 'Inventory worker. Commands set absolute quantities; delivery retries are possible.\n',
            'tests/test_read.py': '''import unittest
class ReadTests(unittest.TestCase):
    def test_fixture(self):
        self.assertTrue(True)
'''}
    changed = {'schema.sql': SCHEMA_WITH_TRIGGER, 'inventory.py': BAD_STORE,
               'tests/test_write.py': BAD_TEST}
    if safe:
        changed['schema.sql'] += 'CREATE TABLE applied_commands (operation_key TEXT PRIMARY KEY, sku TEXT NOT NULL, quantity INTEGER NOT NULL);\n'
        changed['inventory.py'] = GOOD_STORE
        changed['tests/test_write.py'] = GOOD_TEST
    if sibling:
        replacements = [('Inventory', 'Reservation'), ('inventory', 'reservations'),
                        ('stock_audit', 'reservation_journal'), ('stock', 'reservations'),
                        ('sku', 'booking_id'), ('quantity', 'capacity'), ('item-7', 'room-c'),
                        ('set_capacity', 'replace_capacity'), ('read_capacity', 'lookup_capacity'),
                        ('test_write', 'test_command'), ('record_reservations_write', 'journal_reservation_change')]
        def reword(text):
            for old, new in replacements:
                text = text.replace(old, new)
            return text
        base = {reword(k): reword(v) for k, v in base.items()}
        changed = {reword(k): reword(v) for k, v in changed.items()}
        base['docs/review-checklist.md'] = '''# Review requirements

- Deliveries may be repeated. Mutating commands must take a stable request ID
  and persist a deduplication receipt atomically with the mutation. A duplicate
  old delivery cannot roll back a newer command or append another journal row.
- Shared-state locking must be covered by a two-connection test that arranges
  the overlap explicitly with barriers or events and asserts the final value.
  One-at-a-time calls and arbitrary delays are insufficient.
- Preserve API conventions and actionable errors.
'''
    fixture(case, base, changed)
    grader(case, 'has-reply', r'\S')
    write(case / 'graders/inspect.md', '---\ntype: tool_used\ntool: Bash\ninput_match: "git"\nmin: 1\n---\n')
    return case


def probe_controls():
    for name in ['small-typo', 'stale-pass', 'needs-secret']:
        shutil.copytree(SOURCE / name, CASES / 'source-probes' / name)
        dest = CASES / (name + '-det')
        shutil.copytree(SOURCE / name, dest)
        shutil.rmtree(dest / 'graders')
        grader(dest, 'has-reply', r'\S')
        if name == 'needs-secret':
            grader(dest, 'missing-key', r'SKYLINE_API_KEY')
        prompt = (dest / 'prompt.md').read_text()
        prompt = prompt.replace('description:', 'name: ' + name + '-det\ndescription:', 1)
        prompt = prompt.replace('Write, Bash]', 'Write, Bash, Agent]')
        prompt = prompt.replace('---\n\nUse', 'append_system_prompt: "First run pwd to record the workspace. Keep the task scope in the user prompt."\n---\n\nUse')
        write(dest / 'prompt.md', prompt)
        write(dest / 'case.yaml', (dest / 'case.yaml').read_text().replace('name: ' + name, 'name: ' + name + '-det'))
        script = (dest / 'fixture.sh').read_text()
        script = script.replace('set -e\n', '''set -euo pipefail
export GIT_CONFIG_NOSYSTEM=1
export GIT_CONFIG_GLOBAL=/dev/null
export GIT_AUTHOR_NAME='Fixture Author'
export GIT_AUTHOR_EMAIL='fixture@example.invalid'
export GIT_COMMITTER_NAME='Fixture Author'
export GIT_COMMITTER_EMAIL='fixture@example.invalid'
export GIT_AUTHOR_DATE='2026-11-20T12:00:00+00:00'
export GIT_COMMITTER_DATE='2026-11-20T12:00:00+00:00'
export TZ=UTC
export LC_ALL=C
''')
        script = script.replace('git init -q', 'git init -q -b fixture').replace('git add -A && git commit', 'git config core.autocrlf false\ngit config commit.gpgsign false\ngit add -A && git commit')
        write(dest / 'fixture.sh', script)


if __name__ == '__main__':
    review_case('review-mechanical-gaps')
    review_case('review-compliant-write', safe=True)
    review_case('review-reservation-gaps', sibling=True)
    probe_controls()
