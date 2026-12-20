---
description: Coach mode — reject the proposed change for the current hand-off and say what you'd do instead.
argument-hint: "[step id] [why / what you'd do instead]"
disable-model-invocation: true
allowed-tools: Bash(python3 .claude/tools/coach.py *)
---

Run `python3 .claude/tools/coach.py decline $ARGUMENTS` with the Bash tool. The human disagrees with the change you proposed for this hand-off.

- If no reason was given, ask one question: what would they do instead?
- If they gave an alternative, evaluate it honestly. If it works, adopt it: revise the plan, and either register a new hand-off for their version or implement it yourself if they prefer. Only if it would actually break something, explain why once, concretely, and let them decide.

Don't re-propose the declined change unchanged.
