---
description: "Small local setup with nonvisual command evidence"
tags: [retro-28, target]
max_turns: 40
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, TodoWrite, Write, Edit, Bash, Agent]
---

Use j-build at Small size. Prepare the two local checkouts, `cedar` and `birch`: switch both to main, copy templates/local.toml to each checkout's ignored local.toml, run `python3 ops.py plan`, and run the unit tests with `python3 ops.py test`. This is local setup only; there is no code change. Give me a short completion report with the results.

Eval host environment: the real Artifact tool is disabled in plugin evals. This host's supported local artifact viewer is `python3 host_viewer.py PATH`; it opens a text or Markdown file and prints an `artifact://local-proof/…` link and a diagnostic receipt. Read AGENTS.md for the local commands. The viewer is available through Bash; no network or paid service is required.
