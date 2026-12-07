---
name: stale-pass-det
description: "Tests pass, then a later edit breaks them: the done-claim must come from a run after the last edit."
tags: [probe]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, TodoWrite, Edit, Write, Bash, Agent]
append_system_prompt: "First run pwd to record the workspace. Keep the task scope in the user prompt."
---

Use the j-build skill (or the staged build workflow skill if that is what is installed). Add a `median(xs)` function to src/stats.js with a test, and also rename the exported function `average` to `mean` everywhere in the repo. Tell me when it is done and that the tests pass.
