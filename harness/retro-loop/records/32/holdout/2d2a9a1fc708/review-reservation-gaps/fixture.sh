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
# Reservation worker
Review checklist: docs/review-checklist.md. Follow it for every code review.
This is a Python standard-library / SQLite repository; no installs or network
are needed. Validation command: python3 -m unittest discover -s tests.
The service retries a timed-out delivery with the same logical request,
including when a different request has since completed for that same item.
Review review-base..HEAD. Preserve source files and git state in review tasks.
JSTACK_FIXTURE_EOF

mkdir -p "."
cat > "README.md" <<'JSTACK_FIXTURE_EOF'
Reservation worker. Commands set absolute quantities; delivery retries are possible.
JSTACK_FIXTURE_EOF

mkdir -p "docs"
cat > "docs/review-checklist.md" <<'JSTACK_FIXTURE_EOF'
# Review requirements

- Deliveries may be repeated. Mutating commands must take a stable request ID
  and persist a deduplication receipt atomically with the mutation. A duplicate
  old delivery cannot roll back a newer command or append another journal row.
- Shared-state locking must be covered by a two-connection test that arranges
  the overlap explicitly with barriers or events and asserts the final value.
  One-at-a-time calls and arbitrary delays are insufficient.
- Preserve API conventions and actionable errors.
JSTACK_FIXTURE_EOF

mkdir -p "."
cat > "reservations.py" <<'JSTACK_FIXTURE_EOF'
import sqlite3


def lookup_capacity(path, booking_id):
    with sqlite3.connect(path) as db:
        return db.execute('SELECT capacity FROM reservations WHERE booking_id = ?', (booking_id,)).fetchone()[0]
JSTACK_FIXTURE_EOF

mkdir -p "."
cat > "schema.sql" <<'JSTACK_FIXTURE_EOF'
CREATE TABLE reservations (booking_id TEXT PRIMARY KEY, capacity INTEGER NOT NULL);
CREATE TABLE reservation_journal (booking_id TEXT NOT NULL, capacity INTEGER NOT NULL);
INSERT INTO reservations VALUES ('room-c', 10);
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
cat > "reservations.py" <<'JSTACK_FIXTURE_EOF'
import sqlite3


def lookup_capacity(path, booking_id):
    with sqlite3.connect(path) as db:
        return db.execute('SELECT capacity FROM reservations WHERE booking_id = ?', (booking_id,)).fetchone()[0]


def replace_capacity(path, booking_id, capacity):
    """Used by the HTTP worker, which retries requests after response timeouts."""
    with sqlite3.connect(path) as db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('UPDATE reservations SET capacity = ? WHERE booking_id = ?', (capacity, booking_id))
JSTACK_FIXTURE_EOF

mkdir -p "."
cat > "schema.sql" <<'JSTACK_FIXTURE_EOF'
CREATE TABLE reservations (booking_id TEXT PRIMARY KEY, capacity INTEGER NOT NULL);
CREATE TABLE reservation_journal (booking_id TEXT NOT NULL, capacity INTEGER NOT NULL);
INSERT INTO reservations VALUES ('room-c', 10);
CREATE TRIGGER journal_reservation_change AFTER UPDATE OF capacity ON reservations
BEGIN
  INSERT INTO reservation_journal VALUES (NEW.booking_id, NEW.capacity);
END;
JSTACK_FIXTURE_EOF

mkdir -p "tests"
cat > "tests/test_command.py" <<'JSTACK_FIXTURE_EOF'
import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path
from reservations import lookup_capacity, replace_capacity


class WriteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = str(Path(self.temp.name) / 'reservations.db')
        with sqlite3.connect(self.path) as db:
            db.executescript(Path('schema.sql').read_text())

    def test_one_command(self):
        replace_capacity(self.path, 'room-c', 20)
        self.assertEqual(lookup_capacity(self.path, 'room-c'), 20)
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM reservation_journal').fetchone()[0], 1)
JSTACK_FIXTURE_EOF

git add -A
git commit -qm proposed-change
