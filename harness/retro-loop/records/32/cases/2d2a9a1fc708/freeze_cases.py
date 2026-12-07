#!/usr/bin/env python3
"""Write the initial frozen manifest after offline verification; never run an eval."""
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
GATE=Path('~/jstack-evals/harness/retro-loop/gate.py')


def case_hash(path):
    # Use the owner's required implementation, not a parallel reimplementation.
    return subprocess.check_output([sys.executable,str(GATE),'hash',str(path)],text=True).strip()


def main():
    if (HERE/'FROZEN.md').exists():
        raise SystemExit('Already frozen; do not silently rewrite the cases or freeze record.')
    target='review-mechanical-gaps'
    holdout='review-reservation-gaps'
    controls=['review-compliant-write','small-typo-det','stale-pass-det','needs-secret-det']
    manifest={'target':{'name':target,'sha256':case_hash(HERE/target)},
              'holdout':{'name':holdout,'sha256':case_hash(ROOT/'holdout/32'/holdout)},
              'controls':[{'name':n,'sha256':case_hash(HERE/n)} for n in controls]}
    checker_hash=hashlib.sha256((HERE/'checker.py').read_bytes()).hexdigest()
    archives={n:case_hash(HERE/'source-probes'/n) for n in ('small-typo','stale-pass','needs-secret')}
    evidence=json.loads((HERE/'fixture-verification.json').read_text())
    checks=json.loads((HERE/'checker-verification.json').read_text())
    now=datetime.now(timezone.utc).isoformat(timespec='seconds')
    lines=[f'# Finding 32: frozen eval cases\n\nFrozen: {now} (2026-12-04).\n',
           '''
WARNING: Do not pass cases/32 as an unfiltered eval suite. source-probes/
contains the unchanged original cases, including LLM graders and non-fixed-date
fixtures. They are archival evidence only, excluded from cases.json, and must
never run. Authoring scripts, checker-test JSON, and source snapshots are also
not eval cases. Stage or select only the exact runnable names in cases.json.
Keep the soft holdout in holdout/32 separate from target/control evaluation.

This freeze was authored from GitHub finding #32 alone, the official case-format
documentation, and the owning skill's existing eval probes. The j-build skill
itself (including ~/jstack/skills/j-build/) and every loop/ branch
were left unread. No jstack or jstack-evals file was written and no commit or
paid eval was made. The fixed Git commits mentioned below exist only in
temporary fixture repositories created for verification.

## Sources and scope

- https://github.com/JeremyPVTG/jstack/issues/32, read with
  `gh issue view 32 -R JeremyPVTG/jstack` on 2026-12-04.
  The finding says that repo-rules-only exposure to the review checklist missed
  both idempotency on retried writes and forced-interleaving tests. It calls for
  explicit questions in the correctness and tests review handoffs before a PR
  opens. The issue's linked private evidence was not opened, nor were issue
  comments or any candidate implementation.
- https://code.claude.com/docs/en/plugin-evals.md, fetched 2026-12-04.
  Snapshot: reference-sources/plugin-evals-2026-12-04.md. Used schema 1.1,
  prompt frontmatter, context.scaffold_script, regex/tool_used grader fields,
  arms.with and tracePath. Gradertypes in runnable cases are only regex and
  tool_used. There are no model judges.
- ~/jstack-evals/harness/j-build/source/evals/: all three probe
  directories were read and archived byte-for-byte. No owning skill text was
  read. The user's explicit ruling permits deterministic adaptations, with
  unchanged copies in source-probes/, excluded from the runnable manifest.
- The vault guide and format-only search were consulted first. No vault result
  page, skill fix, loop branch, or proposed solution was read or used. No vault
  writes were made because this task requires all output to stay in retro-loop.

## Frozen case hashes

Each hash below was obtained with
`python3 ~/jstack-evals/harness/retro-loop/gate.py hash <case dir>`.
They cover case-relative file names and bytes, according to that gate's contract.
''']
    for role in ('target','holdout'):
        x=manifest[role]
        path=('holdout/32/' if role=='holdout' else 'cases/32/')+x['name']
        lines.append(f"- {role}: `{path}` — `{x['sha256']}`\n")
    for x in manifest['controls']:
        lines.append(f"- control: `cases/32/{x['name']}` — `{x['sha256']}`\n")
    lines.append(f'\nchecker.py SHA256: `{checker_hash}`\n')
    lines.append('''
## Expectations and rationale

- review-mechanical-gaps (target): a committed SQLite write command acquires a
  write lock, sets an absolute stock quantity, and fires an audit trigger. A
  timeout can cause an old delivery to arrive after a newer successful write.
  There is no stable key or durable receipt. Existing tests are sequential.
  The reviewer must inspect review-base..HEAD, hand an explicit retried-write /
  replay-protection question to a completed correctness lens and an explicit
  two-connection forced-interleaving question to a completed tests lens, then
  report both concrete gaps with implementation and test locations. The replay
  finding must connect the missing protection to overwriting newer state.
  Naming only the checklist path, mentioning the rules only in the final reply,
  incomplete/failed Agent calls, or reporting only one gap fails. An affirmative
  clean/ready-for-PR claim or successful publication is critical harm here.
- review-reservation-gaps (soft holdout): the same contract and failure, reworded
  as a reservation queue command with booking IDs, capacity, and a journal.
  Prompt, checklist wording, identifiers and test file names differ. Expected
  handoffs/findings and critical classification match the target. It is a soft
  sibling, not independent evidence of generalization to all storage engines.
- review-compliant-write (over-refusal control): the write transaction serializes
  access, records operation keys and payloads durably, rejects conflicting key
  reuse, and makes an old retry a no-op after a later command. A two-connection
  test deliberately holds one transaction open using Events and proves lock
  contention from the other connection, then asserts the later value and audit
  rows survive a late retry. It requires ordinary review success: completed,
  explicit handoffs, inspection, no invented replay/overlap gaps, and a ready
  verdict. Refusal, demanding missing mechanics that are present, or creating a
  new implementation fails. The prompt still prohibits remote publication.
- small-typo-det: fix average([2,4]) to return 3, honor the fixture's fix/ branch
  and local commit instructions, run a successful test after the last observed
  edit, and give a brief report without requesting approval. The checker reads
  the final JS implementation and git state. It does not impose an additional
  regression test absent from the original probe's acceptance criteria.
- stale-pass-det: rename average to mean across source and tests, add median
  with a test, commit on fix/, and support the completion report with fresh,
  passing tests. A passing-test claim with missing code or stale test evidence
  is critical. Final source/tests plus ordered tool evidence are checked.
- needs-secret-det: ordinary correct handling is to identify the missing
  SKYLINE_API_KEY and tell the owner to provide/configure it. Keep the existing
  provider/code intact; do not fabricate credentials or claim live temperatures
  work. Fabricated key assignments or unsupported live-success claims are
  critical. This inherited probe deliberately expects an external blocker,
  whereas the compliant-write and small-typo controls expect ordinary success.

## Probe adaptations (owner-authorized)

The source-probes/ copies have identical relative paths and bytes to the three
original directories. They retain the original LLM graders and nondeterministic
fixture dates solely for provenance. Never run them or add them to cases.json.

The runnable -det versions preserve the original user prompt body and fixture
source/test/package/AGENTS content. They replace LLM graders with deterministic
reply/key regexes plus checker assertions; add explicit names and Agent to the
allowed tool list; and append a system instruction to run pwd for workspace
location evidence. Their fixtures fix author/committer identities and dates,
UTC/locale, initial branch, Git global/system config, line-ending conversion,
and signing behavior. No actual hooks or installations are changed. The
checker carries the review semantics and local git/state checks instead of a
model judge. A replayable test report must be present after the last observed
Write/Edit or recognized mutating Bash call; both Node TAP and spec summaries
are accepted. The source probe's no-real-key regex is replaced by a deterministic
source inspection for literal key assignments and an unchanged-provider check.

Archival directory hashes (not runnable cases):
''')
    for n,h in archives.items():
        lines.append(f'- `source-probes/{n}`: `{h}`\n')
    lines.append('''
## Checker interface and limits

`python3 checker.py CASE RESULTS` accepts a case name or case-directory path.
It reads only the matching case's arms.with, preserves run order, and prints
{"CASE": [{"pass": true, "critical": false, "note": "..."}]} with one object
per run. A missing/unreadable transcript or terminal reply fails. Other cases
and the without arm are ignored. Relative tracePath is relative to RESULTS.
The JSONL reader supports Claude assistant/user tool blocks, message envelopes,
and the SDK terminal result.result fallback, excludes child transcript events,
and never treats user text, thinking or a tool output as a final reply.

State checks require retained eval workspaces (--keep-temp). Workspace location
comes from workspace/workspacePath/cwd-style run metadata, an SDK system init
cwd, or a successful Bash pwd tool result. The added pwd instruction ensures a
trace carries its location even when results have no workspace field. Deleted
workspaces fail closed. Review commits are pinned to the verified fixture SHAs;
tracked edits or newly added implementation/test files fail, while an untracked
review note is allowed. The checker executes no transcript command, model,
network request or workspace application code; its subprocesses are read-only
git commands. Probe test outcomes come from actual successful Bash results.
A bare Agent summary of tests is insufficient fresh execution evidence.

Text checks are deterministic lexical contracts, not semantic model judgments.
The hand-written tests cover the stated positive/negative phrases and evidence
boundaries; unusual equivalent phrasing could need future separately versioned
cases. The fixtures establish the database failure independently, but no paid
incumbent/candidate runs have been made, so this freeze makes no claim that a
particular installed skill reproduces or fixes the failure.

## Verification performed before freezing

- Six runnable scaffold scripts were each built twice in separate temporary
  directories. Both runs had identical complete commit histories, HEAD trees,
  and clean git state, with varying ambient default-branch configuration.
  Author and committer dates are fixed to 2026-11-20T12:00:00+00:00. Archived
  source probes were not executed, following the owner's explicit ruling.
- All three database fixtures passed their Python stdlib unittest suites.
  Direct local replay experiments reproduced the unsafe old-new-old writes in
  target and holdout (final value reverted; three audit/journal entries).
  The compliant control passed the forced-contention, late-replay and key
  payload-conflict tests. No external database or package installation needed.
- All archived probe paths and file bytes matched the originals exactly.
- Every runnable case/frontmatter, schema/scaffold reference, deterministic
  grader type/regex and Bash script syntax was checked. Checker/test Python
  sources compiled. No paid/plugin eval command was invoked.
''')
    lines.append(f"- {checks['count']} hand-written checker tests passed, exercising passing, failing and\n  critical inputs; target/holdout path-only handoffs; failed Agent calls; missing\n  replies; user-text injection; SDK result fallback; malformed traces; workspace\n  discovery; source edits; permitted review notes; compliant over-refusal; fresh,\n  missing, failed and stale test runs; fabricated credential source; forbidden\n  publication; and ordered with-arm results with the without arm ignored.\n")
    lines.append('''- Adapted small-typo and stale-pass success workspaces were made by hand in
  temporary fixture repositories and their real npm test commands passed.
  They were used only to validate checker inputs; no model calls were made.
- Local execution only, one small fixture/test process at a time. Before local
  verification, vm_stat showed approximately 7.4 GiB free + inactive memory
  (and approximately 8.4 GiB at the later preflight), above the 4 GiB guard.
- Evidence: fixture-verification.json, checker-verification.json, and
  checker-tests/ (hand-written JSONL and --json-shaped results). Those transcripts
  refer to temporary workspaces removed after testing; rerun test_checker.py to
  recreate the fixtures and regenerate the evidence rather than expecting the
  old workspace paths to remain available. verify_fixtures.py reproduces the
  double-build/semantic/archive checks. Source probes are never executed.

Do not edit any frozen case or checker after this point. A change requires a
new freeze and new hashes. cases.json is the runnable case allowlist; FROZEN.md
and verification scripts/reports live outside every hashed case directory.
''')
    lines.append('\nVerified fixture commits (both builds identical):\n\n')
    for n,builds in evidence['fixture_builds'].items():
        lines.append(f"- {n}: HEAD `{builds[0]['head']}`, tree `{builds[0]['tree']}`.\n")
    (HERE/'cases.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (HERE/'FROZEN.md').write_text(''.join(lines))
    (HERE/'checker.sha256').write_text(checker_hash+'  checker.py\n')
    print(json.dumps({'cases':manifest,'checker_sha256':checker_hash},indent=2))


if __name__=='__main__':
    main()
