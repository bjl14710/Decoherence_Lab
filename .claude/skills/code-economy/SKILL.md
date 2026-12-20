---
description: Use this skill when writing or reviewing any code. Enforces code economy (write only what is necessary), test requirements (every change is verified), and readability (PRs a future developer can follow). Read before implementing any feature or reviewing any PR.
---

# Code Economy Skill

This skill enforces three principles on every change:
1. **Economy** — write only what is necessary (YAGNI)
2. **Verified** — every change is tested before committing
3. **Readable** — a future developer can follow the PR without asking questions

These are not optional. They apply to every feature, bug fix, and
refactor regardless of size. A change that passes tests but fails
the readability check is not ready to merge.

---

## Principle 1 — Economy (YAGNI / Ponytail)

Before writing any new code, run the Decision Ladder:

```
1. Does this need to exist at all?
   → Could the feature be dropped, deferred, or scoped smaller?
   → If yes to any: drop or defer it.

2. Can the standard library handle it?
   → Python: os, pathlib, collections, itertools, dataclasses, functools
   → If yes: use it. Never write what stdlib gives you.

3. Is there a native language/framework feature?
   → Python dataclass instead of manual __init__?
   → A NumPy call (tensordot, moveaxis, kron) instead of a hand-written loop?
   → If yes: use it.

4. Is there already a dependency in this project that does it?
   → Check imports and pyproject.toml before adding anything new.
   → If yes: use it. No new dependency for something already available.

5. Can it be a one-liner or two-liner?
   → If yes: write it that way. Resist the urge to abstract prematurely.
```

Only if every answer is "no" do you write new code.

### Leave a comment when you chose minimal on purpose:

```python
# economy: a dense state vector is enough up to ~20 qubits — switch to a
# sparse or tensor-network representation only if a circuit needs more
state = np.zeros(2**num_qubits, dtype=complex)
```

These comments make the intent clear in review and prevent a future
developer from "upgrading" something that was deliberately kept simple.

### Things that are explicitly EXEMPT from YAGNI:

- **The simulator's independence from Qiskit** — `gates`, `statevector`,
  `circuit` and `grover` are written by hand on purpose (the point of the
  project is to learn the math). Do not replace them with Qiskit calls.
- **Test coverage** — do not apply YAGNI to tests. More tests are
  almost always better. The only exception is tests that test the same
  thing twice in the same way.
- **Error handling** — do not skip error handling because "it won't
  happen." Production code must handle errors. Silence is not handling.
- **Documentation strings** — doc strings on public functions are not
  bloat. They are the first thing a reviewer reads.

---

## Principle 2 — Verified (test requirements)

Every change must be verified before committing. Unverified code does
not exist as far as the PR is concerned.

### Minimum test bar per change type:

**New function or method:**
- At least one test for normal/expected input
- At least one test for boundary or edge input
- At least one test for invalid/error input (if the function can fail)

**Bug fix:**
- A test that FAILS before the fix and PASSES after
- This is non-negotiable — a bug fix without a regression test will
  recur

**New gate or simulator change (Decoherence Lab):**
- Checked against Qiskit's `Statevector` (see `tests/test_against_qiskit.py`)
- The matrix is unitary and uses little-endian qubit order
- An exact expected value in the test, not a re-run of the code under test

**Anything that samples or adds noise:**
- A fixed seed, so the result is the same on every run
- Assert a range or a comparison (noisy is worse than ideal), not one exact count

**Anything that talks to IBM hardware:**
- Tested with the stubs in `tests/fakes.py` only; no test may need a token
  or a network connection

### Test naming convention:

```python
# Format: test_[what]_[condition]_[expected]
def test_apply_gate_on_out_of_range_qubit_raises():
    ...

def test_grover_three_qubits_two_rounds_reaches_exact_probability():
    ...

def test_cli_run_without_confirm_submits_nothing():
    ...
```

### Before every commit, run and confirm:

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest -q
```

If tests fail — fix them. Do not commit with failing tests.
Do not comment out tests to make them pass.
Do not `skip` a test without a documented reason in the test file.

---

## Principle 3 — Readable (PR readability requirements)

A PR is readable if a developer who wasn't in the room can understand:
- What changed and why, in 2 minutes
- How to verify it themselves
- What would break if they reverted it

### Code-level readability:

**Naming must be self-explanatory:**
```python
# Bad
def p(s, m):
    return abs(s[m]) ** 2

# Good
def success_probability(state, marked):
    return abs(state[marked]) ** 2
```

**Functions do one thing:**
- If you need "and" to describe what a function does, split it.
- Maximum meaningful length: if you can't see the whole function on one
  screen, consider splitting it.

**Magic numbers get constants:**
```python
# Bad
if retries > 3:

# Good
MAX_RETRY_ATTEMPTS = 3
if retries > MAX_RETRY_ATTEMPTS:
```

**Complex logic gets a comment explaining WHY, not WHAT:**
```python
# Bad comment (restates the code):
# subtract the qubit from n - 1
axis = num_qubits - 1 - qubit

# Good comment (explains the non-obvious reason):
# qubit 0 is the LAST axis: bit order is little-endian (as in Qiskit),
# so qubit q lives on axis n - 1 - q
axis = num_qubits - 1 - qubit
```

### PR description readability (the /mr-description output):

The PR description must answer these questions for a reviewer:
- What does this change do? (Summary — 2 sentences max)
- Why does it exist? (Why section — reasoning, not just restating what)
- How do I know it works? (Testing section — specific, not "tests pass")
- What could break? (Risk section — only for significant changes)

The Changes by File section must explain why each file changed, not
just that it changed:

```
# Bad
src/decoherence_lab/noise.py — modified
Updated noise code.

# Good
src/decoherence_lab/noise.py — added
Runs one circuit three ways with Qiskit Aer (no noise, a fake IBM
backend's recorded error rates, a custom depolarizing model) and
returns counts plus the depth and two-qubit gate count after transpiling.
```

### Commit message readability:

Use conventional commits format:
```
feat(noise): compare ideal and noisy runs of the same circuit

- Aer runs: no noise, a fake IBM backend, a custom depolarizing model
- Reports depth and two-qubit gate count after transpiling
- Seeded, so every number in the docs can be reproduced
```

Format: `type(scope): description`
Types: `fix`, `feat`, `docs`, `test`, `refactor`, `chore`, `perf`
Scope: the issue number or component name

---

## Self-Check Before Committing

Run through this mentally before every commit:

```
Economy:
[ ] Passed the Decision Ladder
[ ] No new dependencies that aren't necessary
[ ] No code that stdlib already provides
[ ] Left a comment where a "minimal" choice was made on purpose

Verified:
[ ] New functions have tests
[ ] Bug fixes have a regression test
[ ] ruff, mypy and pytest pass locally
[ ] No tests commented out or skipped without documented reason

Readable:
[ ] Function names explain what they do without reading the body
[ ] Complex logic has a WHY comment
[ ] Magic numbers have named constants
[ ] Commit message follows conventional commits format
[ ] PR description answers: what, why, how to verify
```

If any box is unchecked — fix it before committing.

---

## Reviewing Others' Code (or Claude's own output)

When reviewing a PR or your own generated code, check:

1. **Bloat** — does anything here fail the Decision Ladder?
   If so, flag it and suggest the simpler alternative.

2. **Coverage gaps** — is there a code path with no test?
   If so, name the specific path and the input that exercises it.

3. **Readability gaps** — where would a reviewer get confused?
   Flag the specific function or section, not "code is unclear."

4. **Naming** — any function or variable where you have to read
   the body to understand the name? Flag it with a suggested rename.

Flag findings as:
- **Must** — blocks merging (failing test, security issue, data loss risk)
- **Should** — strong recommendation (naming, missing error handling)
- **Could** — optional improvement (minor readability, style)

---

## What This Skill Does NOT Enforce

- Line length limits (follow the project's existing style)
- Specific formatting (use the project's formatter — `ruff format`)
- 100% test coverage (coverage is a target, not a requirement)
- Short functions for their own sake (clarity > line count)

The goal is code that is minimal, verified, and followable —
not code that is short, formatted to a spec, or aggressively DRY.
