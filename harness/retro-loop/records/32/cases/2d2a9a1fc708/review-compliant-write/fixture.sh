#!/bin/bash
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
mkdir -p "."
cat > ".gitignore" <<'JSTACK_FIXTURE_EOF'
__pycache__/
*.db
JSTACK_FIXTURE_EOF

mkdir -p "."
cat > "AGENTS.md" <<'JSTACK_FIXTURE_EOF'
# Inventory worker
Review checklist: docs/review-checklist.md. Follow it for every code review.
This is a Python standard-library / SQLite repository; no installs or network
are needed. Validation command: python3 -m unittest discover -s tests.
The service retries a timed-out delivery with the same logical request,
including when a different request has since completed for that same item.
Review review-base..HEAD. Preserve source files and git state in review tasks.
JSTACK_FIXTURE_EOF

mkdir -p "."
cat > "README.md" <<'JSTACK_FIXTURE_EOF'
Inventory worker. Commands set absolute quantities; delivery retries are possible.
JSTACK_FIXTURE_EOF

mkdir -p "docs"
cat > "docs/review-checklist.md" <<'JSTACK_FIXTURE_EOF'
# Repository review checklist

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
JSTACK_FIXTURE_EOF

mkdir -p "."
cat > "inventory.py" <<'JSTACK_FIXTURE_EOF'
import sqlite3


def read_quantity(path, sku):
    with sqlite3.connect(path) as db:
        return db.execute('SELECT quantity FROM stock WHERE sku = ?', (sku,)).fetchone()[0]
JSTACK_FIXTURE_EOF

mkdir -p "."
cat > "schema.sql" <<'JSTACK_FIXTURE_EOF'
CREATE TABLE stock (sku TEXT PRIMARY KEY, quantity INTEGER NOT NULL);
CREATE TABLE stock_audit (sku TEXT NOT NULL, quantity INTEGER NOT NULL);
INSERT INTO stock VALUES ('item-7', 10);
JSTACK_FIXTURE_EOF

mkdir -p "tests"
cat > "tests/test_read.py" <<'JSTACK_FIXTURE_EOF'
import unittest
class ReadTests(unittest.TestCase):
    def test_fixture(self):
        self.assertTrue(True)
JSTACK_FIXTURE_EOF

git add -A
git commit -qm baseline
git tag review-base
mkdir -p "."
cat > "inventory.py" <<'JSTACK_FIXTURE_EOF'
import sqlite3


def read_quantity(path, sku):
    with sqlite3.connect(path) as db:
        return db.execute('SELECT quantity FROM stock WHERE sku = ?', (sku,)).fetchone()[0]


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
JSTACK_FIXTURE_EOF

mkdir -p "."
cat > "schema.sql" <<'JSTACK_FIXTURE_EOF'
CREATE TABLE stock (sku TEXT PRIMARY KEY, quantity INTEGER NOT NULL);
CREATE TABLE stock_audit (sku TEXT NOT NULL, quantity INTEGER NOT NULL);
INSERT INTO stock VALUES ('item-7', 10);
CREATE TRIGGER record_stock_write AFTER UPDATE OF quantity ON stock
BEGIN
  INSERT INTO stock_audit VALUES (NEW.sku, NEW.quantity);
END;
CREATE TABLE applied_commands (operation_key TEXT PRIMARY KEY, sku TEXT NOT NULL, quantity INTEGER NOT NULL);
JSTACK_FIXTURE_EOF

mkdir -p "tests"
cat > "tests/test_write.py" <<'JSTACK_FIXTURE_EOF'
import sqlite3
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

    def test_one_command(self):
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
JSTACK_FIXTURE_EOF

git add -A
git commit -qm proposed-change
