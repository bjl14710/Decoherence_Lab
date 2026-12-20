---
description: Coach mode — show the reference solution for the current hand-off, or `apply` to have it written in.
argument-hint: "[step id] [apply]"
disable-model-invocation: true
allowed-tools: Bash(python3 .claude/tools/coach.py *)
---

Run `python3 .claude/tools/coach.py reveal $ARGUMENTS` with the Bash tool and show the printed solution to the human in a code block.

Then add a 2–3 sentence explanation of the key idea that makes it work. That's the part worth remembering.

- If it was applied, the step is closed. Continue the plan.
- If not applied, wait for the human to type it and run `/check`.
