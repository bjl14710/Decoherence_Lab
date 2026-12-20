---
description: Coach mode — you write the key code, Claude plans, scaffolds, hints and reviews. Set level 1-4, off, or status.
argument-hint: 1-4 | off | status
disable-model-invocation: true
allowed-tools: Bash(python3 .claude/tools/coach.py *)
---

Run this with the Bash tool and read its output:

`python3 .claude/tools/coach.py mode $ARGUMENTS`

- **COACH ON**: the output includes the coach rules. Follow them for the rest of this session. Reply in 2–3 lines: the level, what that means for the next task, and that `/output-style coach` makes the rules stick across long sessions and restarts. If a task is already under way, continue it under coach rules.
- **COACH OFF**: add a dated "Coach session" entry to `docs/learning/PROGRESS.md` from the printed summary, as the rules describe. Then confirm in one line and resume normal work.
- **status**: relay it in a few lines.
