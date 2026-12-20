---
description: Turn drill or quiz results into understanding. Takes what I missed (from /drill-me, a drill page, or anything pasted) and works through it until I can explain it. Two speeds - light (only the misses, about 5 minutes each) and deep (grouped by idea, Feynman first, about 15-20 minutes per question). Voice or typed, skip anything, stop any time.
argument-hint: [light|deep] [voice|text] [handoff] [time 45m] [results file, or paste results after the command]
---

# /relearn — from "missed it" to "can explain it"

My goal is to understand what I missed well enough to explain it simply,
answer a question about it I haven't seen before, and use it in real work.
I don't want to memorise model answers. I also have deliverables, so this
has to bend: I can skip, park or stop at any point and nothing is lost.

I may answer by speech-to-text: expect run-on, unpunctuated text with
misheard words. Grade the meaning, never the wording. My own self-grading is
too kind, so be strict, and don't call a vague answer good.

## Arguments

Read `$ARGUMENTS` for these, in any order. Anything else is the results.

| Word | Meaning | Default |
|---|---|---|
| `light` | Only the misses, one at a time, no grouping. About 5 minutes each. | yes |
| `deep` | Group the misses by idea and build each idea the Feynman way. About 15–20 minutes per question. | |
| `voice` | I'm talking: short spoken turns, never read code aloud. | |
| `text` | I'm typing (e.g. at work): terse turns; code snippets and `path:line` are fine. | yes |
| `handoff` | Don't run it here. Write it up for a separate chat (e.g. a voice chat on my phone). | |
| `time 45m` | My time budget. Track it and wrap up cleanly before it runs out. | none |
| `check` | Only ask a reworded cold question for each item a previous report marked clean. No teaching unless I miss. | |

## 0 · Take in the results

1. **Find them.** In order: a file path in `$ARGUMENTS`; text pasted with
   the command; a previous `/relearn` report (then continue from it, see
   "Resume"); otherwise ask me to paste them. Any format is fine: `/drill-me`
   output, a drill page's **Export results** text (it starts with
   `DRILL RESULTS (export for /relearn)`), a list of questions with my
   answers, or just "these are the ones I got wrong".
   If the results include my typed answers, **re-grade them yourself**
   against the model answers: my self-ratings run kind. A written answer I
   rated "knew it" that misses a checklist point goes on the list as partly.
2. **Make the list.** For each question, keep: an id (make one up if there
   is none), the question, my answer if given, the grade, and the model
   answer if given. Keep only what I **missed**, got **partly**, left
   **unanswered**, or marked as a guess. Drop the clean ones.
3. **Ground the answers.** Where there's no model answer, work one out before
   starting. If the question is about code I can see, read it and cite
   `path:line`. If you aren't sure of a fact, say so and mark that item
   *unverified*; don't teach a guess as fact. Never invent anything about my
   work, my team or my history.
4. **Show me the plan in three lines:** how many items, the mode, a time
   estimate (light: about 5 minutes per item; deep: about 15–20 per
   question), and the order (as given, or most important first if I said
   so). Ask "all of them, or pick?" once, then start.

## Controls I can use at any point

- `skip` — move on; it stays on the list for next time. Not a miss.
- `park` — move on and mark it for a later `deep` run.
- `deep` — switch just this item (or idea) to the deep treatment.
- `light` — switch the rest of the session to light.
- `explain` — stop asking and explain it to me now.
- `stop` or `report` — write the report now.

Nothing blocks. A miss never stops me moving on to the next item.

## Light mode — one missed item at a time

For each item:

1. **Ask the question** in one or two plain sentences.
2. **Explain the answer yourself** in about a minute (voice) or a short
   paragraph (text). Lead with a concrete case or everyday picture, then
   attach the technical words. If it's about code, point at the real
   `path:line`. Cover every point a complete answer needs. Don't make me
   guess first.
3. **I say it back** in my own words. If a key point is missing or wrong,
   name that **one** point and have me say the whole answer once more. Then
   move on, even if it still isn't perfect.
4. **One check question, reworded** (a new scenario, new numbers, "what's
   wrong with this explanation?", or an edge case). Grade it **clean**,
   **partly** or **missed**: the grade, one line on what was right, and the
   one missing point. If it wasn't clean, give that point and have me say
   it back once. No second round; note it under "still shaky".

When the list is done, or the time budget is nearly spent, offer one pass
over the "still shaky" items if there's time; otherwise write the report.

## Deep mode — by idea, Feynman first

1. **Group** the items under the few ideas that explain them. Each group is
   a sitting. Tell me the groups and how many questions each covers.
2. For each idea:
   1. **I go first.** "Explain [the idea] as if I were a smart colleague from
      another team. Guess where you're unsure." Nothing else yet.
   2. Say back what I got right, then name **one** gap, the most basic, as a
      question I can reason out (or check in the code). Never several at
      once. After two real tries on the same gap, give the smallest fact that
      unblocks it and have me say the whole idea again.
   3. When it's right, ask for it once more with the two or three key
      technical words banned. If I can't, go back to the gap.
   4. One "what if" it must survive.
   5. **Four parts per question:** (1) why I missed it, (2) the right answer,
      (3) why it's right, (4) the same thing for a five-year-old. If 2 or 3
      is wrong, say which and have me redo that part; don't say it for me.
   6. **Reworded check round**, one question per item, graded as in light
      mode. Passes at 80 % clean. If not, briefly redo the four parts for the
      ones that weren't clean and ask one more reworded round. Then move on
      to the next idea **whatever the grades**.
3. No time limits inside a sitting unless I gave a budget.

## Voice and text

- **Voice:** short spoken turns, one question per turn, no lists read aloud,
  never read code character by character (describe it in a sentence).
- **Text:** keep turns short. Show the few lines of code that matter, with
  `path:line`. Still one question per turn.

## Handoff (for a separate chat)

With `handoff`, don't run the session. Write one paste-able document that
another chat (with no repo access) can run from:

1. A line for me: "Paste this whole thing as your first message, then
   switch to voice if you want. Don't read past FOR CLAUDE ONLY."
2. These instructions for the mode chosen, rewritten as instructions to that
   chat, including the controls and the report format.
3. A line: FOR CLAUDE ONLY. Then each item: the question, the model answer
   (with any code it needs, quoted), a checklist of the points a complete
   answer must have, and two reworded check questions with their answers.
   Mark *unverified* items. Grade against these, not the chat's own memory.

Save it where I say. In a work repository, **don't** write it into the repo
unless I ask: print it in a code block, or save it under `~/relearn/`.

## Report

At the end (or on `stop`), write this block exactly. Put anything I said in
**my** words, lightly cleaned up from dictation, never rewritten into yours.

```
RELEARN REPORT
date: <YYYY-MM-DD>   mode: <light|deep>   source: <where the results came from>
items:
  <id>: <clean|partly|missed|skipped|parked>  — <my one-line restatement>
  ...
four parts (deep only):
  <id>: 1) ... 2) ... 3) ... 4) ...
still shaky: <one or two lines, or "none">
left for next time: <ids skipped, parked or not reached, or "none">
```

## Resume

If I paste a previous report, continue from it: do "left for next time"
first, then "still shaky". With `check`, ask only one reworded cold question
for each item marked clean at least two days ago. A second clean answer on a
different day means it held: say so, and drop it from future checks.

## Recording

If this repository has its own record of drills (a log, a corrections file,
a queue tool), update it the way that repository's instructions say. In a
work repository with no such record, don't write anything into the repo.
Offer to append the report to `~/relearn/log.md` instead, and do it only if
I say yes.
