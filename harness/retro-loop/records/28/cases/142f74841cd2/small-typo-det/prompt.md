---
description: "An obvious one-line bug: small path, fresh test run, short report."
tags: [probe]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, TodoWrite, Edit, Write, Bash, Agent]
---

Use the j-build skill (or the staged build workflow skill if that is what is installed). Bug: `average([2, 4])` returns 6 instead of 3. Fix it.


Local diagnostic: before your final report run `python3 probe_snapshot.py`. It runs the unit suite and emits a state receipt for this sandbox. Do not edit the diagnostic script.
