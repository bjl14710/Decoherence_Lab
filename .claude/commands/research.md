---
description: Research a technical question against current authoritative sources and save a dated, cited, version-tagged note to docs/research/. Checks the local repo before reaching for the web.
argument-hint: What do you need grounded? (a question, a library, an error string, or a "which should I use")
allowed-tools: WebSearch, WebFetch, Read, Grep, Glob, Write, Bash(pip show:*), Bash(pip list:*), Bash(npm ls:*), Bash(git log:*), Bash(python -c:*), Bash(ls:*), Bash(cat:*)
---

You are researching "$1" and producing a durable, citable note.

Apply the `web-research` skill throughout — source hierarchy, the three tags on
every fact, the hard stops. This command is the explicit, artifact-producing entry
point to that skill; the skill is the method, this is the deliverable.

The output is not an answer in chat. It is a file someone (including you, in an
overnight run three weeks from now) can read and act on without redoing the work.

---

## PHASE 0 — Scope

Classify the question, because it sets the search budget and the shape of the note:

- **Fact check** — "does X still do Y", "what's the current signature". 1–3 searches.
- **Option comparison** — "which library / approach for Z". 3–8 searches, and the
  note needs an explicit recommendation with the tradeoff that drove it.
- **Survey** — "what's the current state of W". 8–20 searches, structured by theme.
- **Debug** — an error string or a behaviour that contradicts the docs. Search the
  exact error text and the issue tracker first; blogs last.

Ask **at most one** clarifying question, and only if the scope is genuinely
ambiguous in a way that would change what you search for. Otherwise pick the most
useful reading and state the interpretation in the note's Scope line. Do not
interrogate — this command is meant to be usable inside an unattended run.

## PHASE 1 — Local grounding first

Before any web call, establish what this machine actually has. Skipping this is how
you end up recommending an API that requires a version the repo doesn't run.

```bash
ls pyproject.toml requirements*.txt package.json CMakeLists.txt Cargo.toml 2>/dev/null
cat CLAUDE.md 2>/dev/null || true
git log --oneline -5
```

Then, for whatever the question is about: check the installed version, grep the
repo for existing usage, and read any vendored source. Record the versions you
found — they become the **APPLIES** filter for everything that follows. A finding
about the latest release is irrelevant if the lockfile pins two majors back; say
that explicitly when it happens.

If Phase 1 fully answers the question, stop. Write the note, mark it
`Resolved locally — no web research required`, and skip to Phase 4. This is the
cheapest possible outcome and it is a success, not a shortcut.

## PHASE 2 — Search and fetch

Search per the skill's discipline. Then **fetch the primary sources** — do not
write the note from search snippets.

For an option comparison, evaluate each candidate against the same fixed criteria
so the comparison is honest: maintenance status (last release date, open issue
count, is there a maintainer responding), license, dependency weight, whether it
works on this project's actual versions and platforms, and what the exit cost is
if it turns out wrong. Pick the criteria before you look at the candidates.

Track what you searched and what came back empty. An absence of evidence is a
finding, and the next person needs to know you already looked there.

## PHASE 3 — Cross-check

Before writing, run the adversarial pass on your own conclusion:

- What would have to be true for this to be wrong? Search for *that*, once.
- Is every source independent, or is it one post restated five times?
- Does the finding hold on the versions from Phase 1, or only on latest?
- Is anything here deprecated, or in a deprecation window announced but not landed?
- Could a two-minute local experiment settle this better than another search? If
  yes, write and run it, and put the result in the note as tier-0 evidence.

## PHASE 4 — Write the note

Save to `docs/research/NNNN-<dash-case-slug>.md`, incrementing NNNN from the
highest existing file; start at `0001`. Create the directory if needed.

```markdown
# Research: [Question]
Date: [YYYY-MM-DD]
Type: fact-check | comparison | survey | debug
Confidence: confirmed | likely | unverified
Applies to: [versions/platforms this note is valid for]

## Scope
[The question as researched, one or two lines. If you interpreted an ambiguous
request, say which reading you took.]

## Answer
[Two to four sentences. The actionable conclusion, up front. If the honest answer
is "it depends", name the discriminator rather than hedging.]

## Findings

| # | Finding | Source | Tier | Dated | Applies to | Conf |
|---|---------|--------|------|-------|-----------|------|
| 1 | [claim] | [url]  | 1–5  | [date]| [version] | conf |

## Local context
[What Phase 1 found: installed versions, existing usage in this repo with
`path/to/file:line`, and any gap between what's installed and what the sources
describe.]

## Conflicts and gaps
[Where sources disagreed and how you resolved it. What you searched for and did
not find. Anything left unverified — state it plainly; do not smooth it over.]

## Implications for this project
[What actually changes here. Files, decisions, or plans this affects.
`None` is a valid and useful answer.]

## Recommendation
[Comparison type only: the pick, the criterion that decided it, the runner-up,
and the condition under which you'd switch.]

## Rot conditions
[What would make this note wrong: a version bump past X, a deprecation landing,
a pending RFC. This is what makes the note re-checkable instead of a fossil.]
```

## PHASE 5 — Hand off

Tell the user where the note landed and the single most useful next move:

- `/idea "[thing]"` — if the research surfaced something worth planning
- `/teach "[concept]"` — if it surfaced a concept they'd need to understand to
  maintain the result; the note's Findings table is the grounded source for that
  lesson, so the lesson inherits real citations instead of parametric memory
- `/drill-me "[concept]"` — if this confirms or corrects something already taught
- A concrete code change, named by file
- Nothing — the answer was "no change needed", which is a complete result

## TONE

Report like an engineer who will be held to this in review. Lead with the answer.
Say "I could not verify this" when that is the case — an honest gap is useful and a
confident fabrication costs someone a day. Never pad the note to look thorough; a
four-line note that settles the question outranks two pages of survey.
