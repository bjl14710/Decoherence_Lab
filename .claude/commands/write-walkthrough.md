---
description: Write a walkthrough doc tracing a request or feature through every layer it touches
---

For the request / feature "$1" (e.g. "POST /api/submit", "the fork-a-subject flow"):

1. MAP THE LAYERS:
   - Start at the user-visible entry point (UI button, CLI command, HTTP
     route, etc.).
   - Identify every code layer the request passes through, in order.
   - For each layer, note the file path and the key function(s).
2. WRITE ONE SECTION PER LAYER:
   - Number them in execution order.
   - For each section:
     - Quote the file:line pattern so readers can navigate fast.
     - Explain what the layer does in plain English.
     - Highlight any non-obvious behavior (sanitization, defaults,
       singletons, lazy initialization, timeouts).
3. INCLUDE A "WHERE TO EXTEND" SECTION:
   - List the natural extension points for this flow (new language, new
     content kind, new endpoint, etc.).
   - For each, the minimum file list a contributor would touch.
4. PLACEMENT:
   - Save to `docs/walkthroughs/NN-<slug>.md` where NN is the next
     available number in the directory.
   - Add a line to `docs/walkthroughs/README.md` linking the new file.

Tone: assume the reader is a competent developer who is new to *this*
codebase. They need orientation, not theory. Keep file paths inline,
keep sentences short.

Do NOT modify production code as part of this command. If the
walkthrough surfaces a bug, flag it and stop — write the walkthrough
against current behavior, not desired behavior.
