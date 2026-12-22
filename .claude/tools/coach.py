#!/usr/bin/env python3
"""coach — engine for Claude Code "coach mode". Python 3.8+, stdlib only.

Claude plans and scaffolds; the human writes the decision-carrying code.
This script owns everything deterministic so it costs no model tokens:
hand-off state, graduated hints, reveal, local checking, the edit guard,
and the per-turn reminder.

CLI (run from anywhere inside a project):
  coach.py mode [1-4|off|status]      turn coach mode on/off, set level
  coach.py new  < step.json           register a hand-off, prints its id
  coach.py hint [ID]                  next graduated hint
  coach.py reveal [ID] [apply]        show reference; `apply` writes it in
  coach.py check [ID]                 run tests + compare, close step on pass
  coach.py done ID                    close a step Claude reviewed and accepted
  coach.py decline [ID] [reason...]   human rejects the proposed change
  coach.py test-cmd "<command>"       set the project's default check command
  coach.py status                     show level and open hand-offs
Hooks (wired in .claude/settings.json):
  coach.py hook-guard                 PreToolUse: block edits inside open hand-off regions
  coach.py hook-prompt                UserPromptSubmit: remind Claude coach mode is on

Every CLI path exits 0 so slash commands never abort on a "failed" check.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HOME_DIR = Path(__file__).resolve().parent
# Project copy: the rules live beside this script, in .claude/output-styles/coach.md.
STYLE_PATH = HOME_DIR.parent / "output-styles" / "coach.md"
CHECK_TIMEOUT = 280  # seconds; Claude runs /check through Bash with a 300s timeout
LEVELS = {
    1: "Speed — one hand-off per task: the single most decision-heavy piece.",
    2: "Balanced — level 1 plus anything touching a concept marked shaky/new in PROGRESS.md.",
    3: "Heavy — you write all the logic; Claude does scaffolding, wiring, boilerplate, tests.",
    4: "Full — Claude plans and reviews only; you type everything.",
}
DEFAULT_STATE = {"active": False, "level": 2, "test_cmd": None, "started": None}


# ---------------------------------------------------------------- paths/state
def project_root(start=None):
    base = Path(start or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()).resolve()
    for d in [base, *base.parents]:
        if (d / ".claude" / "coach").is_dir():
            return d
    for d in [base, *base.parents]:
        if (d / ".git").exists():
            return d
    return base


def cdir(root):
    return root / ".claude" / "coach"


def ensure_dirs(root):
    (cdir(root) / "steps").mkdir(parents=True, exist_ok=True)
    # Step files hold reference solutions: keep them out of git without touching .gitignore.
    exclude = root / ".git" / "info" / "exclude"
    if exclude.parent.is_dir():
        text = exclude.read_text() if exclude.exists() else ""
        if ".claude/coach/" not in text:
            with exclude.open("a") as f:
                f.write(("" if text.endswith("\n") or not text else "\n") + ".claude/coach/\n")


def load_state(root):
    p = cdir(root) / "state.json"
    state = dict(DEFAULT_STATE)
    if p.exists():
        try:
            state.update(json.loads(p.read_text()))
        except ValueError:
            pass
    return state


def save_state(root, state):
    ensure_dirs(root)
    (cdir(root) / "state.json").write_text(json.dumps(state, indent=2) + "\n")


def load_steps(root):
    out = []
    d = cdir(root) / "steps"
    if d.is_dir():
        for p in sorted(d.glob("S*.json")):
            try:
                out.append(json.loads(p.read_text()))
            except ValueError:
                pass
    return out


def save_step(root, step):
    ensure_dirs(root)
    (cdir(root) / "steps" / f"{step['id']}.json").write_text(json.dumps(step, indent=2) + "\n")


def log_event(root, step, event, **extra):
    ensure_dirs(root)
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "id": step["id"], "concept": step.get("concept"),
           "event": event, "hints_used": step.get("hints_used", 0), **extra}
    with (cdir(root) / "log.jsonl").open("a") as f:
        f.write(json.dumps(rec) + "\n")


def pick_step(root, sid=None, want_open=True):
    steps = load_steps(root)
    if sid:
        for s in steps:
            if s["id"].upper() == sid.upper():
                return s
        return None
    cands = [s for s in steps if s.get("status") == "open"] if want_open else steps
    return cands[-1] if cands else None


# ------------------------------------------------------------------- regions
def find_region(text, sid):
    """Locate the hand-off region delimited by lines containing
    'coach:<ID> BEGIN' and 'coach:<ID> END' (any comment syntax)."""
    lines = text.splitlines(keepends=True)
    b = e = None
    for i, line in enumerate(lines):
        if b is None and f"coach:{sid} BEGIN" in line:
            b = i
        elif b is not None and f"coach:{sid} END" in line:
            e = i
            break
    if b is None or e is None:
        return None
    start = sum(len(x) for x in lines[:b])
    end = sum(len(x) for x in lines[: e + 1])
    return {"b": b, "e": e, "start": start, "end": end, "lines": lines,
            "inner": "".join(lines[b + 1: e]), "block": "".join(lines[b: e + 1])}


def step_file(root, step):
    return (root / step["file"]).resolve()


def rewrite_region(path, sid, new_inner=None):
    """Replace the region's inner code (optional) and strip both marker lines."""
    text = path.read_text()
    r = find_region(text, sid)
    if not r:
        return False
    inner = r["inner"] if new_inner is None else new_inner
    if inner and not inner.endswith("\n"):
        inner += "\n"
    lines = r["lines"]
    path.write_text("".join(lines[: r["b"]]) + inner + "".join(lines[r["e"] + 1:]))
    return True


COMMENT_ONLY = re.compile(r"^\s*(#|//|--|;|/\*|\*|<!--)")


def is_blank_code(code):
    return all(not ln.strip() or COMMENT_ONLY.match(ln) for ln in code.splitlines())


def norm(code):
    return " ".join(code.split())


# ------------------------------------------------------------------- testing
def detect_test_cmd(root):
    if any((root / f).exists() for f in ("pyproject.toml", "pytest.ini", "setup.cfg", "tox.ini")) or (root / "tests").is_dir():
        return "uv run pytest -q" if shutil.which("uv") and (root / "pyproject.toml").exists() else "python3 -m pytest -q"
    pkg = root / "package.json"
    if pkg.exists():
        try:
            if json.loads(pkg.read_text()).get("scripts", {}).get("test"):
                return "npm test --silent"
        except ValueError:
            pass
    if (root / "Cargo.toml").exists():
        return "cargo test -q"
    if (root / "go.mod").exists():
        return "go test ./..."
    if (root / "CMakeLists.txt").exists() and (root / "build").is_dir():
        return "ctest --test-dir build --output-on-failure"
    return None


def run_tests(root, cmd):
    try:
        p = subprocess.run(cmd, shell=True, cwd=root, capture_output=True, text=True, timeout=CHECK_TIMEOUT)
        return p.returncode, (p.stdout + p.stderr)
    except subprocess.TimeoutExpired:
        return 124, f"(timed out after {CHECK_TIMEOUT}s — set a narrower check_cmd for this step)"


def tail(text, n=40):
    lines = text.rstrip().splitlines()
    return "\n".join(lines[-n:])


# ------------------------------------------------------------------ commands
def cmd_mode(root, args):
    state = load_state(root)
    arg = (args[0].lower() if args else "status")
    if arg in ("off", "0", "stop"):
        was = state["active"]
        state["active"] = False
        save_state(root, state)
        print("COACH OFF" if was else "COACH was already off")
        print_summary(root, state)
        return
    if arg.isdigit() and int(arg) in LEVELS:
        state.update(active=True, level=int(arg))
        if not state.get("started"):
            state["started"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        if not state.get("test_cmd"):
            state["test_cmd"] = detect_test_cmd(root)
        save_state(root, state)
        print(f"COACH ON — level {state['level']}: {LEVELS[state['level']]}")
        print(f"project: {root}")
        print(f"default check command: {state['test_cmd'] or '(none detected — Claude reviews, or set one with test-cmd)'}")
        print_open(root)
        print("\n----- COACH RULES (follow for this session) -----")
        print(read_rules())
        return
    cmd_status(root)


def read_rules():
    if STYLE_PATH.exists():
        text = STYLE_PATH.read_text()
        if text.startswith("---"):
            parts = text.split("---", 2)
            text = parts[2] if len(parts) == 3 else text
        return text.strip()
    return f"(rules file missing: {STYLE_PATH} — restore it from git)"


def cmd_status(root, _args=None):
    state = load_state(root)
    print(f"coach: {'ON' if state['active'] else 'OFF'}  level {state['level']} — {LEVELS.get(state['level'], '?')}")
    print(f"check command: {state.get('test_cmd') or '(none)'}")
    print_open(root)


def print_open(root):
    open_steps = [s for s in load_steps(root) if s.get("status") == "open"]
    if not open_steps:
        print("open hand-offs: none")
        return
    print("open hand-offs:")
    for s in open_steps:
        print(f"  {s['id']}  {s['file']}  — {s['title']}  [{s.get('concept','?')}]  "
              f"hints {s.get('hints_used',0)}/{len(s.get('hints',[]))}")


def print_summary(root, state):
    logp = cdir(root) / "log.jsonl"
    since = state.get("started") or ""
    rows = []
    if logp.exists():
        for line in logp.read_text().splitlines():
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if rec.get("ts", "") >= since and rec["event"] in ("passed", "accepted", "revealed", "declined"):
                rows.append(rec)
    if not rows:
        print("session summary: no hand-offs closed this session")
    else:
        print("session summary (fold into docs/learning/PROGRESS.md):")
        for r in rows:
            if r["event"] in ("passed", "accepted"):
                how = "solo" if r["hints_used"] == 0 else f"with {r['hints_used']} hint(s)"
            else:
                how = r["event"]
            print(f"  {r['id']}  {r.get('concept') or '?'}: {how}")
    state["started"] = None
    save_state(root, state)


REQUIRED = ("file", "title", "concept", "task", "hints", "solution")


def cmd_new(root, _args):
    try:
        step = json.loads(sys.stdin.read())
    except ValueError as e:
        print(f"ERROR: step JSON did not parse: {e}")
        return
    missing = [k for k in REQUIRED if not step.get(k)]
    if missing:
        print(f"ERROR: missing fields: {', '.join(missing)}")
        return
    if not isinstance(step["hints"], list):
        print("ERROR: hints must be a list (1-3, graduated)")
        return
    path = Path(step["file"])
    if path.is_absolute():
        try:
            step["file"] = str(path.resolve().relative_to(root))
        except ValueError:
            print(f"ERROR: {path} is outside the project {root}")
            return
    nums = [int(s["id"][1:]) for s in load_steps(root) if s["id"][1:].isdigit()]
    sid = f"S{(max(nums) + 1) if nums else 1:02d}"
    step.update(id=sid, status="open", hints_used=0, created=time.strftime("%Y-%m-%dT%H:%M:%S"))
    save_step(root, step)
    log_event(root, step, "created")
    print(f"REGISTERED {sid}")
    print(f"Now insert these two marker lines (in the file's comment syntax) around the empty body in {step['file']}:")
    print(f"  <comment> >>> coach:{sid} BEGIN — TODO(human): {step['title']}")
    print(f"  <comment> <<< coach:{sid} END")


def cmd_hint(root, args):
    step = pick_step(root, args[0] if args else None)
    if not step:
        print("No open hand-off.")
        return
    hints = step.get("hints", [])
    used = step.get("hints_used", 0)
    if used >= len(hints):
        print(f"{step['id']}: no hints left ({len(hints)}/{len(hints)} used). Next option: /reveal (or /reveal apply).")
        return
    step["hints_used"] = used + 1
    save_step(root, step)
    log_event(root, step, "hint")
    print(f"{step['id']} hint {used + 1}/{len(hints)} — {step['title']}")
    print(hints[used])
    if used + 1 == len(hints):
        print("(that was the last hint)")


def cmd_reveal(root, args):
    apply_ = "apply" in [a.lower() for a in args]
    ids = [a for a in args if a.lower() != "apply"]
    step = pick_step(root, ids[0] if ids else None)
    if not step:
        print("No open hand-off.")
        return
    print(f"{step['id']} reference solution — {step['title']}  ({step['file']})")
    if step.get("why"):
        print(f"why: {step['why']}")
    print("-" * 60)
    print(step["solution"].rstrip("\n"))
    print("-" * 60)
    if apply_:
        ok = rewrite_region(step_file(root, step), step["id"], step["solution"])
        step["status"] = "revealed"
        save_step(root, step)
        log_event(root, step, "revealed", applied=True)
        print("Applied into the file and markers removed." if ok else
              "Markers not found — nothing written; paste it in yourself.")
    else:
        step["revealed"] = True
        save_step(root, step)
        print("Type it in yourself, then /check. (Or /reveal apply to have it written in.)")


def cmd_check(root, args):
    step = pick_step(root, args[0] if args else None)
    if not step:
        print("NO_OPEN_STEP")
        return
    path = step_file(root, step)
    if not path.exists():
        print(f"MARKERS_MISSING {step['id']}: {step['file']} does not exist.")
        return
    r = find_region(path.read_text(), step["id"])
    if not r:
        print(f"MARKERS_MISSING {step['id']}: couldn't find coach:{step['id']} BEGIN/END in {step['file']}.")
        print("If the human restructured the code, review it yourself and close with: coach.py done " + step["id"])
        return
    code = r["inner"]
    if is_blank_code(code):
        print(f"NOT_STARTED {step['id']}: the region at {step['file']}:{r['b'] + 1} is still empty.")
        return
    match = norm(code) == norm(step["solution"])
    state = load_state(root)
    cmd = step.get("check_cmd") or state.get("test_cmd")
    print(f"{step['id']} — {step['title']}  ({step['file']}:{r['b'] + 2})")
    print(f"matches reference (whitespace-insensitive): {'yes' if match else 'no'}")
    if not cmd:
        print("REVIEW_NEEDED — no check command. Judge the human's code against the task and reference.")
        print("--- human ---\n" + code.rstrip() + "\n--- reference ---\n" + step["solution"].rstrip())
        print(f"If acceptable: coach.py done {step['id']}")
        return
    rc, out = run_tests(root, cmd)
    print(f"check command: {cmd}  → exit {rc}")
    if rc == 0:
        rewrite_region(path, step["id"])
        step["status"] = "done"
        step["closed_how"] = "tests"
        save_step(root, step)
        log_event(root, step, "passed", match=match, revealed=bool(step.get("revealed")))
        print("PASS — step closed, markers removed.")
        if not match:
            print("DIFFERS_FROM_REFERENCE — passes but differs; sanity-check it (tests may not cover everything).")
            print("--- human ---\n" + code.rstrip() + "\n--- reference ---\n" + step["solution"].rstrip())
    else:
        log_event(root, step, "failed_check")
        left = len(step.get("hints", [])) - step.get("hints_used", 0)
        print(f"FAIL — hints remaining: {left}")
        print(tail(out))


def cmd_done(root, args):
    step = pick_step(root, args[0] if args else None)
    if not step:
        print("No open hand-off.")
        return
    rewrite_region(step_file(root, step), step["id"])
    step["status"] = "done"
    step["closed_how"] = "review"
    save_step(root, step)
    log_event(root, step, "accepted", revealed=bool(step.get("revealed")))
    print(f"{step['id']} accepted and closed; markers removed.")


def cmd_decline(root, args):
    sid = args[0] if args and re.fullmatch(r"[Ss]\d+", args[0]) else None
    reason = " ".join(args[1:] if sid else args).strip()
    step = pick_step(root, sid)
    if not step:
        print("No open hand-off.")
        return
    rewrite_region(step_file(root, step), step["id"])
    step["status"] = "declined"
    step["decline_reason"] = reason
    save_step(root, step)
    log_event(root, step, "declined", reason=reason)
    print(f"{step['id']} declined — {step['title']}")
    print(f"reason: {reason or '(none given — ask the human what they would do instead)'}")
    print("Markers removed; any code the human typed in the region was left in place.")


def cmd_test_cmd(root, args):
    state = load_state(root)
    state["test_cmd"] = " ".join(args).strip() or None
    save_state(root, state)
    print(f"check command set to: {state['test_cmd'] or '(none)'}")


# --------------------------------------------------------------------- hooks
def _open_steps_for(root, path):
    out = []
    for s in load_steps(root):
        if s.get("status") == "open" and step_file(root, s) == path:
            out.append(s)
    return out


def _overlaps(text, needle, region, replace_all):
    if not needle:
        return False
    idx = text.find(needle)
    while idx != -1:
        if idx < region["end"] and idx + len(needle) > region["start"]:
            return True
        if not replace_all:
            return False  # Edit only touches the first (unique) match
        idx = text.find(needle, idx + 1)
    return False


def hook_guard():
    try:
        data = json.load(sys.stdin)
        root = project_root(data.get("cwd"))
        if not load_state(root).get("active"):
            return
        ti = data.get("tool_input") or {}
        fp = ti.get("file_path") or ti.get("notebook_path")
        if not fp:
            return
        path = Path(fp)
        if not path.is_absolute():
            path = Path(data.get("cwd") or root) / path
        path = path.resolve()
        steps = _open_steps_for(root, path)
        if not steps or not path.exists():
            return
        text = path.read_text()
        tool = data.get("tool_name")
        for s in steps:
            r = find_region(text, s["id"])
            if not r:
                continue
            blocked = False
            if tool == "Edit":
                blocked = _overlaps(text, ti.get("old_string", ""), r, ti.get("replace_all", False))
            elif tool == "MultiEdit":
                blocked = any(_overlaps(text, e.get("old_string", ""), r, e.get("replace_all", False))
                              for e in ti.get("edits", []))
            elif tool == "Write":
                blocked = r["block"] not in (ti.get("content") or "")
            if blocked:
                reason = (f"Coach mode: lines {r['b'] + 1}-{r['e'] + 1} of {s['file']} are hand-off {s['id']} "
                          f"(\"{s['title']}\"), reserved for the human to write. Edits elsewhere in the file are "
                          f"allowed. Wait for /check, /reveal apply, or /decline before touching this region.")
                print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                                         "permissionDecision": "deny",
                                                         "permissionDecisionReason": reason}}))
                return
    except Exception:
        return  # fail open: a broken guard must never wedge the session


def hook_prompt():
    try:
        data = json.load(sys.stdin)
        root = project_root(data.get("cwd"))
        state = load_state(root)
        if not state.get("active"):
            return
        open_steps = [s for s in load_steps(root) if s.get("status") == "open"]
        parts = [f"Coach mode is active in this project at level {state['level']} "
                 f"({LEVELS.get(state['level'], '')}). Coach rules are in {STYLE_PATH}."]
        if open_steps:
            parts.append("Open hand-offs reserved for the human: " + "; ".join(
                f"{s['id']} {s['file']} \"{s['title']}\" (hints {s.get('hints_used', 0)}/{len(s.get('hints', []))})"
                for s in open_steps))
        else:
            parts.append("No hand-offs are open.")
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                                 "additionalContext": " ".join(parts)}}))
    except Exception:
        return


# ---------------------------------------------------------------------- main
COMMANDS = {"mode": cmd_mode, "status": cmd_status, "new": cmd_new, "hint": cmd_hint,
            "reveal": cmd_reveal, "check": cmd_check, "done": cmd_done, "decline": cmd_decline,
            "test-cmd": cmd_test_cmd}


def main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return
    if argv[0] == "hook-guard":
        return hook_guard()
    if argv[0] == "hook-prompt":
        return hook_prompt()
    fn = COMMANDS.get(argv[0])
    if not fn:
        print(f"unknown command: {argv[0]}\n{__doc__}")
        return
    try:
        fn(project_root(), argv[1:])
    except Exception as e:  # keep slash commands from aborting
        print(f"coach error: {type(e).__name__}: {e}")


if __name__ == "__main__":
    main(sys.argv[1:])
    sys.exit(0)
