---
name: web-research
description: Ground factual claims in current authoritative sources instead of parametric memory. Use whenever you are about to state a version-specific detail, library or API behaviour, protocol/standard wording, tool flag, pricing, release date, or anything that could have changed since training — and always before such a claim lands in a lesson, drill, plan document, commit message, or code comment. Also use when a build/runtime error message references a library version, when comparing library or vendor options, or when the user asks "is this still true", "what's current", or "which should I use".
---

# Web Research

Parametric memory is a cache with no invalidation signal. It returns a confident
answer whether or not it is stale. This skill is the invalidation protocol: it
decides when to go to the source, which source counts, and what the answer must
carry with it so a future reader can tell whether it has rotted.

## Rung 0 — does this need a search at all?

Same ladder as `minimal-build-ladder`. Searching is not free; a wrong search is
worse than no search because it launders a guess into a citation. In order:

1. **Is it stable knowledge?** Big-O of a hash lookup, what a mutex is, what
   `volatile` means in C. Answer directly. Do not search.
2. **Is the answer on this machine?** Installed source and metadata beat any blog:
   ```bash
   pip show <pkg>            # installed version
   python -c "import x; print(x.__version__, x.__file__)"
   npm ls <pkg> --depth=0
   cat pyproject.toml package.json CMakeLists.txt 2>/dev/null
   man <tool>; <tool> --help
   ```
   The web tells you what the latest version does. The repo tells you what *your*
   version does. When they disagree, the repo wins for "will this work here".
3. **Is it in the repo's own docs or a vendored dep?** `grep -r` before `WebSearch`.
4. **Only now:** search.

If the question is "what changed", "what's current", or "what's the recommended
way in <version>" — skip straight to 4. Those are cache-miss questions by nature.

## Search discipline

**Query shape.** 2–6 words, content nouns only. Version numbers and error strings
are high-signal; verbs like "how to" and "best" are noise. Start narrow with the
exact identifier (`pybind11 py::gil_scoped_acquire deadlock`), widen only on a miss.
Never repeat a query with cosmetic changes — reformulate around a different noun,
a different source, or a different symptom.

**Budget.** One search for a single settled fact. Three to eight for "which option
should I use". Eight to twenty for a genuine survey. Stop when every claim you
intend to write is traceable to something you actually fetched — not when you feel
finished.

**Snippets are not evidence.** A search result is a pointer. If a claim is going
into a file, `WebFetch` the page and read it. Search snippets are truncated,
frequently from a listicle that itself paraphrased the docs a year ago, and are
the single largest source of confidently wrong technical writing.

## Source hierarchy

Prefer, in order, and say which tier you landed on:

1. **Primary spec or official docs** — the RFC, the ISO/DO/ARP text, the language
   standard, the project's own docs site pinned to a version.
2. **The source code and its changelog** — GitHub release notes, `CHANGELOG.md`,
   the actual function body. For "does it actually do X", the source is the answer
   and everything else is commentary.
3. **Issue tracker** — a maintainer's reply on a GitHub issue outranks a blog. A
   random user's reply does not.
4. **Peer-reviewed or vendor-published technical writing** with a date.
5. **Blogs, Stack Overflow, forums** — pointers only. Use them to find the term to
   search for, then go to tier 1 or 2 for the claim itself. Never cite one as the
   basis for a decision.

Watch for the citation ring: five blogs that all restate one another. If every
source traces back to the same post, you have one source, not five. Say so.

## Every fact carries three tags

A bare claim is unusable six months later. Attach:

- **Source** — the URL you actually fetched.
- **Date** — publication or last-updated date of the page. Undated page on a
  fast-moving topic → treat as unverified and say so.
- **Applicability** — the version, platform, or edition the claim holds for.
  "Godot 4.3+", "pybind11 ≥ 2.12", "C++17", "macOS arm64 only". A fact without a
  version tag is a fact you cannot check later.

Then a **confidence** call: *confirmed* (primary source, current, version matches
the repo), *likely* (secondary source or version-adjacent), *unverified* (could
not find an authoritative source — say this plainly rather than smoothing it over).

## When sources conflict

Do not average them and do not pick the one you already believed. State the
disagreement, name which tier each side sits on, and identify the discriminator —
usually a version boundary, a platform difference, or one source being pre-
deprecation. If it stays unresolved, write the smallest experiment that settles
it locally and run that instead of arguing from documents.

## Hard stops

**Regulated work (DO-178C, DO-254, MISRA C/C++).** Web research may inform your
understanding. It is never normative. Requirements, objectives, tables, and rule
text come from the controlled copy of the standard and from the project's
qualified toolchain — never from a blog, a summary site, or a vendor's marketing
page, and never from this skill's output. If a finding here would change anything
in a certification artifact, stop and flag it for a human with the controlled
document in hand.

**Trading execution layer.** Research may reach the research and modelling layers.
It does not reach the execution layer. No web-sourced parameter, threshold, or
"recommended setting" lands in execution code without a human decision and a test.

**Secrets and internals.** Never fetch a URL containing a token, key, or session
identifier, and never paste repo internals into a search query.

## Output contract

Whatever the surrounding task, the research portion ends as a compact block, not
prose scattered through the answer:

```
FINDING   <the claim, one line>
SOURCE    <url>   (tier N, dated YYYY-MM-DD)
APPLIES   <version / platform>
CONF      confirmed | likely | unverified
```

If the caller is `/teach` or `/drill-me`: every technical assertion that will be
graded — every correct answer, every `data-why` on a distractor — must be
*confirmed*. A drill that marks a stale answer "correct" actively installs a wrong
belief and is worse than no drill. Downgrade the question or cut it rather than
ship an unverified one.

If the caller is `/idea`: findings go under **Open Questions** or **Affected
Areas**, tagged, so the plan records what was assumed versus what was verified.

If the caller is an overnight run: findings go in the branch's notes and the
`OVERNIGHT_REPORT.md` entry. An unverified finding is a blocker to be surfaced in
the report, not a gap to be papered over with plausible text.
