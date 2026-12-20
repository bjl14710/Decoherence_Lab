---
description: Coach mode — show the next graduated hint for the current hand-off.
argument-hint: "[step id]"
disable-model-invocation: true
allowed-tools: Bash(python3 .claude/tools/coach.py *)
---

Run `python3 .claude/tools/coach.py hint $ARGUMENTS` with the Bash tool. Show the human the hint text exactly as printed, and add nothing else: no extra hints, no code, no commentary.
