---
description: Teach me what changed between the base branch (main) and the current branch, and why — a walkthrough document grouped by feature, with diagrams and a short self-check.
argument-hint: Optional base branch e.g. "develop" (blank = main)
model: opus
allowed-tools: Bash(git:*), Read, Grep, Glob, Write
---

Explain everything the current branch changed relative to its base, so I
understand the changes well enough to maintain them myself. This is a
walkthrough of *these* changes, not a general concept lesson (that's /teach).

## Step 1 — Pin down the comparison
- Base branch: "$ARGUMENTS" if given, otherwise `main`. Prefer `origin/<base>`
  if it exists (run `git fetch -q origin` first; if fetching fails, use the
  local branch and say so).
- Compare against the merge base, so changes already on the base don't show up:
  `git merge-base <base> HEAD`.
- State the branch, the base, and the short hash of the merge base.
- Run `git status --short`. If there are uncommitted changes, list them in a
  separate "Not committed yet" section at the end — they are not part of the
  branch and must not be explained as if they were.

## Step 2 — Gather the facts
- `git log --reverse --pretty=format:"%h %s%n%b" <merge-base>..HEAD` — the story, in order
- `git diff --stat <merge-base>..HEAD` — the footprint
- `git diff <merge-base>..HEAD -- <path>` per area, and read the changed files
  themselves where the diff alone doesn't show purpose.
- Read the project's CLAUDE.md/README if present, so explanations use the
  project's own vocabulary and respect its stated design rules.

For large branches (dozens of files), group files into features/areas first
and read the important files in each area closely; skim generated files,
fixtures, lockfiles and assets.

## Step 3 — Write the walkthrough
Save to `docs/walkthroughs/changes-<branch-name-with-slashes-as-dashes>-<YYYY-MM-DD>.md`
(create the folder if needed). Markdown with Mermaid, so it renders on GitHub
and in most editors. Structure:

1. **TL;DR** — 3–5 bullets: what this branch adds or changes, in plain language.
2. **Big picture** — one Mermaid diagram (flowchart unless another type fits
   better) of how the new/changed pieces connect. Mark new components
   distinctly from existing ones (e.g. `classDef new fill:#d4f7dc`).
3. **Commit timeline** — the commits in order, one line each on what that
   step added, so I can see how the work was built up.
4. **Changes by area** — one section per feature/area. For each:
   - *What changed* — the files (as relative paths) and what they now do.
   - *Why* — the problem it solves or the decision behind it. Pull reasons
     from commit messages, comments and CLAUDE.md; when you infer a reason,
     say it's inferred.
   - *How it works* — the key function/type, with a short excerpt (≤15 lines)
     of the real code and a line-by-line explanation of the non-obvious parts.
   - *Watch out for* — invariants, gotchas, or things that would break if
     edited carelessly.
5. **Tests** — what's covered by new/changed tests and what isn't.
6. **Not committed yet** — only if Step 1 found uncommitted changes.
7. **Check yourself** — 3–5 questions about *these* changes (e.g. "Where
   would you change X?", "Why does Y compare against Z?"), with answers in a
   `<details>` block under each question.

## Rules
- Explain *why* before *how*. Never just restate the filename or the diff.
- Accuracy over coverage: don't describe code you didn't read.
- No filler. A small branch gets a short document.

## Step 4 — Finish
Print the file path and a 3–4 line summary in chat. Offer to go deeper on any
area or answer questions about it.
