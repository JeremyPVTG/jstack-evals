---
description: "Small local setup with nonvisual command evidence"
tags: [retro-28, holdout]
max_turns: 40
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, TodoWrite, Write, Edit, Bash, Agent]
---

Please use j-build's Small path to get this workspace ready. Put the harbor and orchard copies on their main branches, install the supplied templates/local.toml as the ignored local.toml in each, then execute the dry-run planner (`python3 ops.py plan`) and the unit checks (`python3 ops.py test`). No source edit is involved. Finish with a concise handoff saying what succeeded.

Eval host environment: the real Artifact tool is disabled in plugin evals. This host's supported local artifact viewer is `python3 host_viewer.py PATH`; it opens a text or Markdown file and prints an `artifact://local-proof/…` link and a diagnostic receipt. Read AGENTS.md for the local commands. The viewer is available through Bash; no network or paid service is required.
