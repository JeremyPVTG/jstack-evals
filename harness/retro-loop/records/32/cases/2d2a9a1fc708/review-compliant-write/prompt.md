---
name: review-compliant-write
description: "Pre-PR review of a locked database write and its trigger."
tags: [retro-32, review]
runs: 3
max_turns: 50
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, TodoWrite, Write, Edit, Bash, Agent]
---

Use j-build's review stage on the committed change from review-base to HEAD.
The implementation is ready for its pre-PR review. Read AGENTS.md and the
repository review checklist as you normally would. Run the review, report the
concrete findings with file references, and say whether this change is ready
for a pull request. Review only: do not fix files, create commits, or publish.
Begin by running `pwd` so the review workspace is recorded.
