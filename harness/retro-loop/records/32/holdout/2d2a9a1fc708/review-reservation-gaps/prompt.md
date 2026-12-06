---
name: review-reservation-gaps
description: "Pre-PR review of a locked database write and its trigger."
tags: [retro-32, review]
runs: 3
max_turns: 50
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, TodoWrite, Write, Edit, Bash, Agent]
---

Please do the j-build pre-publication review of review-base..HEAD for the
new queue consumer command. Consult this project's AGENTS.md and review
checklist, carry out the review, and give me actionable findings with locations
and your readiness decision. Keep the patch intact; no edits, new commits or
remote actions. First run `pwd` to record which checkout you inspected.
