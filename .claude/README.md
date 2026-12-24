# Claude Code configuration for this repository

Commands, subagents, skills and settings that Claude Code loads when it is
started in this repository. They were selected from the owner's general setup
repository (`claude_helper_setup`) on 2026-12-20: the parts that help with
learning, with code quality and with keeping token use low. Material for other
projects (trading, flight software, games, instrument simulation) was left out.

`CLAUDE.md` is new and specific to this project. Read it first.

## What is here

| Folder | Contents |
|---|---|
| `CLAUDE.md` | Project rules: commands, layout, bit order, never invent results, secrets, hardware budget |
| `settings.json` | Permissions and the two coach-mode hooks |
| `commands/` | 28 slash commands (below) |
| `agents/` | 10 subagents: `reviewer`, `strict-reviewer`, `tester`, `test-auditor`, `verifier`, `edge-case-hunter`, `debugger`, `explorer`, `context-compressor`, `security-reviewer` |
| `skills/` | `code-economy` (write less, test everything, readable PRs), `web-research` (check current sources instead of memory) and `video-quantum` (props and scenes for narrated videos; written for this repository) |
| `output-styles/coach.md` | The coach-mode rules |
| `tools/coach.py` | The coach-mode engine (standard library only) |

### Commands

| For | Commands |
|---|---|
| Learning a concept | `/teach`, `/feynman`, `/explain`, `/elaborate`, `/zoom-out` |
| Checking what stuck | `/drill-me`, `/relearn`, `/speak`, `/terms`, `/generate-questions` |
| Learning from changes | `/teach-changes`, `/write-walkthrough`, `/recap`, `/index` |
| Writing the code yourself | `/coach 1-4`, `/hint`, `/check`, `/reveal`, `/decline` |
| Planning | `/grill-me` |
| Code quality | `/review`, `/strict-review`, `/refine`, `/diagnose`, `/audit-tests`, `/research`, `/mr-description` |
| Long sessions | `/handoff` |

The learning commands keep their state in `docs/learning/` (`PROGRESS.md`,
`GLOSSARY.md`, `lessons/`, `drills/`, `vocab/`, `interviews/`) and
`docs/walkthroughs/`. Those files are not ignored by git: commit them if you
want your progress to follow you between machines and cloud sessions.

## What was changed from the originals

Everything else is a straight copy.

- **Coach mode runs from this repository.** The originals call
  `~/.claude/coach/coach.py`; here the engine is `.claude/tools/coach.py` and
  it reads its rules from `.claude/output-styles/coach.md`. The five coach
  commands and the rules file were updated to match. Run them from the
  repository root. Coach state goes in `.claude/coach/`, which is ignored.
- **The hooks stand down if the home setup is installed.** If
  `~/.claude/coach/coach.py` exists, the home hooks already do this job, so the
  project hooks do nothing. Otherwise each would run twice.
- **`skills/code-economy`**: examples and test bars for other projects were
  replaced with ones for this project (check new gates against Qiskit, seed
  anything random, never need a token in a test).
- **`commands/generate-questions.md`**: the example topics in the argument hint.
- **`settings.json`** is new. Not copied from the home settings: the model
  choice, effort level, auto-compact sizes and
  `skipDangerousModePermissionPrompt`, which are personal preferences.
- `ruff` skips `.claude/` (see `pyproject.toml`).

## Settings worth knowing about

- Claude may run the tests, linters and type checker and read git state
  without asking.
- Claude must ask before running `decoherence-lab run ... --confirm`, because
  against a real backend that spends quantum processor time.
- Claude may not read `.env` (the IBM token), force-push, or hard-reset.

## Names that also exist in the home setup

On a machine where the same items are installed in `~/.claude`, a home skill
takes priority over a project skill of the same name, and a project subagent
takes priority over a home subagent of the same name. In a cloud session the
home setup is not present, so this folder is what Claude uses.
