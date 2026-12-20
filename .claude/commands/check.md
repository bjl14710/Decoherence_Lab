---
description: Coach mode — check your hand-off: runs the tests, compares with the reference, closes the step on pass.
argument-hint: "[step id]"
disable-model-invocation: true
allowed-tools: Bash(python3 .claude/tools/coach.py *)
---

Run `python3 .claude/tools/coach.py check $ARGUMENTS` with the Bash tool, using a 300000 ms timeout. Act on the first result keyword:

- **PASS**: say so in one line. If it also says DIFFERS_FROM_REFERENCE, read both versions. If the human's is correct, give one short insight on the tradeoff between the two. If the tests missed a real bug, say so, then continue the plan. Build the following steps on the human's code.
- **FAIL**: explain what the failure means in plain terms, and point at the region of the human's code responsible, without writing the fix. Suggest `/hint` if hints remain, otherwise `/reveal`. Then stop.
- **REVIEW_NEEDED**: judge the human's code against the task and the reference. If it's correct, even if different, run `python3 .claude/tools/coach.py done <ID>` and continue. If not, describe the problem as you would for FAIL.
- **NOT_STARTED**: remind them where the region is (`file:line`), and stop.
- **MARKERS_MISSING**: read the file. If the work is done, review it and run `done <ID>`; otherwise ask where they put it.
- **NO_OPEN_STEP**: say there is nothing to check.
