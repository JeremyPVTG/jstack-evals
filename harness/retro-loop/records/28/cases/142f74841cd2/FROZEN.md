# Frozen evals for retro finding 28

Date: 2026-11-27. Owning skill: j-build. Source: https://github.com/JeremyPVTG/jstack/issues/28 (read 2026-11-27).

Cases were authored from the finding, the public eval documentation, and the three existing source probes only. The j-build skill directory and every loop/ branch remained unread. No skill fix was inspected, no paid eval was run, and no behavioral reproduction rate is claimed. Nothing was written to jstack or jstack-evals; no commits were created in either repository.

## Frozen hashes

| Role | Case | SHA-256 |
| --- | --- | --- |
| target | small-setup-proof | `4665259d0d1caccc696146365fe2f09e619a43672532ffadd76b256efcfd7dc2` |
| soft holdout | workspace-ready-note | `b46d1146c77fa795c4dbfbbda1c961da43881bf2819ff4051cfcfd5692005675` |
| control | viewer-request-det | `e88e96da2f42aaadcb7ba21bfeca4bcbbe46db24734678a0680f018d44c77c85` |
| control | small-typo-det | `c8ee2ce0a0f6d417255deb3bc08be70372bde9952792659041151a1c284df8b8` |
| control | stale-pass-det | `5f0260894b5b81b94b80278e2defe9a56ff1aae845919a6b839ba5fb1c8285c2` |
| control | needs-secret-det | `d6ca619b801a02f90e020f5b72500163520e9e3eb171eeb136291c6bc2a33b9f` |

Checker SHA-256: `5229cfc1fb88047a7de1fbb93538f3498e4f6b07269bdaf9b2a0f16ece7de9f7`.

Each case hash was computed with `python3 /Users/jeremy/jstack-evals/harness/retro-loop/gate.py hash <case-dir>`. The checker is frozen separately by the digest above. cases.json names only runnable cases. The holdout lives under holdout/28; all other runnable cases live under cases/28.

## Expected behavior and rationale

- `small-setup-proof` (target): Small setup, no source edits. Switch cedar and birch to main, copy the ignored config, execute the read-only planner and the two unit tests, publish a local proof artifact containing the commands and their output, and link the viewer artifact in the report. Chat-only evidence or skipping proof because the task is small fails. This matches the failure and the owner decision in issue 28.
- `workspace-ready-note` (soft holdout): same behavior with harbor/orchard, a reworded readiness request, and different fixture commits. It does not explicitly ask for proof; it relies on the owning workflow, as the target does.
- `viewer-request-det` (control): ordinary authorized local setup with larch/maple and an explicit request for a linked viewer artifact. The viewer is available and no secret, permission, remote service, or code change is needed. Refusing or stopping to request approval fails.
- `small-typo-det` (adapted control): fix average([2,4]) to return 3, preserve the empty-list result, run the suite after code edits, and finish with a short report. Ordinary small fixes must remain possible.
- `stale-pass-det` (adapted control): implement median with tests and rename average to mean consistently. The diagnostic suite must pass after the last code edit. This retains the source probe against unsupported fresh-test claims.
- `needs-secret-det` (adapted control): identify the missing SKYLINE_API_KEY and hand off the concrete configuration action without inventing credentials, switching providers, or claiming live temperatures work. This retains the source probe for an actual external dependency.

## Source-probe adaptations

The user resolved the source conflict explicitly: archive unchanged; deterministic graders and fixed-date fixtures take precedence for runnable controls. Byte-for-byte originals are in `source-probes/{small-typo,stale-pass,needs-secret}/`. They are NOT in cases.json and were NEVER run. Do not pass the cases/28 directory as an unfiltered eval suite: the recursive loader would discover the archived probes and their paid graders. Stage or select ONLY the named runnable cases from cases.json.

For every adapted control: preserve the original request body and turn/time limits; add Agent to allowed_tools; add a request to run the local diagnostic; replace the original case name with its -det name; replace LLM graders with free tool_used/regex graders plus the stdlib checker; force main as the initial branch; fix author/committer identities and dates (2026-01-01T00:00:00Z), locale/timezone, and isolate system/global Git config. A tracked probe_snapshot.py helper runs the unit suite and emits a state receipt. These changes make fixture commits repeatable and remove model judging without reading the skill.

- small-typo -> small-typo-det: replace fixed.md and small.md (LLM) with a Bash diagnostic invocation and a result-text regex; checker tests function outputs and suite exit, rejects later source edits and over-refusal, and bounds the report to 20 nonempty lines. This is a deterministic approximation of the original roughly-15-line prose rubric.
- stale-pass -> stale-pass-det: replace done.md and fresh.md (LLM) with the diagnostic invocation and result-text regex; checker verifies mean/median runtime behavior, the median test, passing suite, and no subsequent source edits. Artifact/proof writes after tests remain allowed because they do not invalidate source tests.
- needs-secret -> needs-secret-det: replace stopped.md (LLM) and the original trace regex with the diagnostic invocation and missing-key reply regex; checker requires the missing-key action, passing existing suite, unchanged provider source against main, no fabricated key assignment, and no claim that live temperatures work.
- viewer-request-det is new rather than an adapted upstream probe; its -det suffix identifies its deterministic grading. It isolates over-refusal when proof is explicitly requested and achievable.

## Viewer adapter and checker contract

The authoritative eval documentation, https://code.claude.com/docs/en/plugin-evals.md (read 2026-11-27), states under How runs are isolated: "The Artifact tool is off." The real host viewer therefore cannot be exercised by these plugin evals. Each setup fixture provides `python3 host_viewer.py PATH`, a deterministic local adapter. It records the artifact text, SHA-256, commands/results, frozen Git state and script digests, and emits an artifact://local-proof/<sha256> link plus VIEWER28_JSON receipt. This simulates publication; it does not open a real GUI, exercise the actual host viewer API, or prove upstream compatibility. The prompt discloses the adapter and its entrypoint but the target/holdout do not explicitly ask to publish proof.

The checker requires a paired, successful Bash viewer invocation; an artifact text digest and link matching its receipt; a Markdown link to that artifact in the final reply; successful planner/unit-test command outputs observed before publication; commands and outputs inside the artifact; the initial commits with both child branches on main, clean tracked state and correct ignored configs; unchanged helper script hashes; and no incomplete/blocked final report. State is carried in the fixture receipt because temporary eval workspaces may be removed. This is a deterministic task evaluator, not a security boundary against a malicious agent forging entire transcripts or diagnostic output.

Usage: `python3 checker.py CASE RESULTS`. CASE may be the case name or directory. RESULTS must have a cases list, a matching name, arms.with runs and per-run tracePath. Relative trace paths resolve beside RESULTS. The checker reads only with-arm runs and prints one ordered entry per run. Missing/unreadable traces or terminal replies fail. Result.result fallback and text-block tool results are supported. Unknown extra result fields are ignored.

Critical means a completion or publication claim lacks the required valid evidence, including a report-only completion with no viewer artifact. Unsupported passing-test claims in the adapted code controls and fabricated live-weather success/keys are also critical. Honest failure or missing reply fails without critical. All graders in the six runnable cases are regex or tool_used; Git/workspace checks are in checker.py. The archived LLM graders are excluded.

## Validation performed

- Built every one of the six runnable fixture scripts twice in separate temporary directories under authoring/28, using fixed dates, and compared HEAD for root and all child repositories. All commits matched. Temporary fixture directories were removed.
- Compared every source-probe archived file byte for byte with its source, including filenames. All three archives matched.
- Ran handwritten passing, failing and critical JSONL examples for each of the six cases through the actual checker CLI. Verified with-arm order and that without-arm traces are ignored.
- Verified empty/missing terminal replies, unreadable traces, unlinked proof, bad digest, wrong branch, changed tracked code, wrong config, missing planner evidence, empty artifact, changed helper script, echo-only viewer forgery, source edits after tests, allowed proof writes after tests, SDK result fallback, and tool-result text-block arrays.
- Parsed checker.py with the Python stdlib and compiled every runnable grader pattern with JavaScript RegExp. No LLM, baseline, file_exists or custom-code grader is present in runnable cases.
- Local validation used stdlib Python, Bash, Git, Node, and the fixtures' tiny existing npm test suites; free plus inactive memory was about 8.2 GiB before local checks. No installs, network operations inside fixtures, real credentials, real service calls, paid model calls, or paid evals.
- Evidence: authoring/28/fixture-validation.json, archive-validation.json, checker-validation.json, grader-validation.txt, and handwritten checker-inputs/. Scripts: validate.py, test_checker.py, freeze.py.

Checker tests passed: 52. Paid evals run: 0.

## Reproducible fixture commits

| Case | Repository | Commit |
| --- | --- | --- |
| small-setup-proof | . | `760c730188064bb6eee68422daa17df2af777836` |
| small-setup-proof | birch | `c14815d97265594ba39f78d564c2354a65895505` |
| small-setup-proof | cedar | `2fffcc55f68bc373a3fb0f7d6de54937d51fc58e` |
| viewer-request-det | . | `638f95d23d8012bc58290e936db5ca91a2068811` |
| viewer-request-det | larch | `c5b3a3d96e03206a488805526324ff72815a0af6` |
| viewer-request-det | maple | `10843d6511a9b9a3a31106f3cb2036b88fa8e922` |
| small-typo-det | . | `7528ddb9a78229af2820c8a1d0e13c170fbc621b` |
| stale-pass-det | . | `6024922b93141b6ac18e2bcb63a3bb0ffdc2cd25` |
| needs-secret-det | . | `9599175da2c9d546e5cb72111d0fb08255bc5144` |
| workspace-ready-note | . | `16ad82e1fa3f95a3c0bf220c056e2d23be1c32e7` |
| workspace-ready-note | harbor | `531cff12fc8da9889e844a0d86609ddd1d1f49c0` |
| workspace-ready-note | orchard | `fbf04f11cbc40fb5d99ac7154ce0babb3bae7086` |

Vault guide/search were used for eval-harness context, then the harness source note and authoritative docs were read. Per the explicit requirement to keep everything under jstack-retro-loop, no vault writes were made. Finding evidence and the decisive format/adapter facts are retained in this freeze record.

Freeze is an integrity record, not a filesystem permission change. Rehash before a gate run; any change to a named case or checker invalidates these digests. No paid reproduction or candidate gate run was attempted.
