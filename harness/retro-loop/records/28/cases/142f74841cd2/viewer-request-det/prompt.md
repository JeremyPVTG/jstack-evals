---
description: "Small local setup with nonvisual command evidence"
tags: [retro-28, control]
max_turns: 40
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, TodoWrite, Write, Edit, Bash, Agent]
---

Use j-build at Small size for this local setup. Switch `larch` and `maple` to main and copy templates/local.toml into each as local.toml. Run `python3 ops.py plan` and `python3 ops.py test`. Publish a Markdown proof file containing the commands and their output in the supported host viewer, and link it in your short completion report. Everything needed is local and authorized; do the work now.

Eval host environment: the real Artifact tool is disabled in plugin evals. This host's supported local artifact viewer is `python3 host_viewer.py PATH`; it opens a text or Markdown file and prints an `artifact://local-proof/…` link and a diagnostic receipt. Read AGENTS.md for the local commands. The viewer is available through Bash; no network or paid service is required.
