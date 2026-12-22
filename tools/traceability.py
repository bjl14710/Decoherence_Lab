"""Requirements traceability for the control layer: requirement → code → tests → result.

Reads the requirement IDs from ``docs/control/requirements.md``, the
``Implements: <ID>`` tags in Python docstrings and VHDL comments, the
``Verifies: <ID>`` tags in test docstrings, and the JUnit XML files of the
Python tests and the HDL tests. Writes ``docs/control/traceability.md``.

    uv run pytest --junitxml=build/test-results.xml
    uv run python tools/run_hdl_tests.py                    # writes build/hdl/results.xml
    uv run python tools/traceability.py build/test-results.xml build/hdl/results.xml

Add ``--check`` for what CI runs.

``--check`` writes nothing. It exits with status 1 if a requirement has no
implementation or no test, a tag names an unknown ID, a verifying test did
not pass, or the committed matrix is out of date.
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIREMENTS = ROOT / "docs/control/requirements.md"
MATRIX = ROOT / "docs/control/traceability.md"
SOURCE_DIRS = [ROOT / "src/decoherence_lab/control", ROOT / "hdl/rtl"]
TEST_DIRS = [ROOT / "tests", ROOT / "hdl/tests"]

ID_PATTERN = r"CTL-[A-Z]+-\d{3}"
REQUIREMENT_ROW = re.compile(rf"^\|\s*({ID_PATTERN})\s*\|\s*(.+?)\s*\|\s*$")
TAG = re.compile(rf"(Implements|Verifies):\s*((?:{ID_PATTERN})(?:\s*,\s*{ID_PATTERN})*)")


@dataclass
class Trace:
    """Everything known about the requirements, collected from the repository."""

    requirements: dict[str, str]
    # requirement ID -> "path: name" of each function or VHDL entity that implements it
    implemented_by: dict[str, list[str]] = field(default_factory=lambda: defaultdict(list))
    # requirement ID -> "module.test" of each test that verifies it, as JUnit names it
    verified_by: dict[str, list[str]] = field(default_factory=lambda: defaultdict(list))
    unknown_tags: list[str] = field(default_factory=list)


def read_requirements(path: Path) -> dict[str, str]:
    """Return {ID: text} from the table rows of the requirements document."""
    found: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = REQUIREMENT_ROW.match(line)
        if match:
            if match.group(1) in found:
                raise ValueError(f"requirement {match.group(1)} is defined twice")
            found[match.group(1)] = match.group(2)
    return found


def _docstrings(path: Path) -> list[tuple[str, str]]:
    """Return (qualified name, docstring) for the module and each class and function."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found: list[tuple[str, str]] = []

    def visit(node: ast.AST, prefix: str) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
                name = f"{prefix}{child.name}"
                doc = ast.get_docstring(child)
                if doc:
                    found.append((name, doc))
                visit(child, f"{name}.")

    module_doc = ast.get_docstring(tree)
    if module_doc:
        found.append(("(module)", module_doc))
    visit(tree, "")
    return found


def _vhdl_comments(path: Path) -> list[tuple[str, str]]:
    """Return [(entity name, all comment text)] for a VHDL file with one entity."""
    text = path.read_text(encoding="utf-8")
    entity = re.search(r"^\s*entity\s+(\w+)\s+is", text, re.MULTILINE | re.IGNORECASE)
    comments = "\n".join(re.findall(r"--(.*)", text))
    return [(entity.group(1) if entity else "(file)", comments)]


def _tags(doc: str, kind: str) -> list[str]:
    ids: list[str] = []
    for match in TAG.finditer(doc):
        if match.group(1) == kind:
            ids.extend(re.findall(ID_PATTERN, match.group(2)))
    return ids


def collect(
    requirements_path: Path, source_dirs: list[Path], test_dirs: list[Path], root: Path
) -> Trace:
    """Read the requirements and every tag in the source and test files."""
    trace = Trace(read_requirements(requirements_path))
    for kind, dirs, target in (
        ("Implements", source_dirs, trace.implemented_by),
        ("Verifies", test_dirs, trace.verified_by),
    ):
        for directory in dirs:
            for path in sorted([*directory.rglob("*.py"), *directory.rglob("*.vhd")]):
                relative = path.relative_to(root).as_posix()
                module = relative.removesuffix(".py").replace("/", ".")
                read = _docstrings if path.suffix == ".py" else _vhdl_comments
                for name, doc in read(path):
                    for req in _tags(doc, kind):
                        where = f"{module}.{name}" if kind == "Verifies" else f"{relative}: {name}"
                        if req in trace.requirements:
                            target[req].append(where)
                        else:
                            trace.unknown_tags.append(f"{where} names unknown {req}")
    return trace


def read_results(*paths: Path) -> dict[str, list[str]]:
    """Return {"module.test": [outcome of each case]} from pytest or cocotb JUnit XML files.

    JUnit names a test by its module (and class, if any) plus the function name.
    Parametrized tests have one case per parameter set, and HDL tests one per
    set of generics; all must pass.
    """
    results: dict[str, list[str]] = defaultdict(list)
    for case in (c for path in paths for c in ET.parse(path).getroot().iter("testcase")):
        name = case.get("name", "").split("[", 1)[0]
        test = f"{case.get('classname', '')}.{name}"
        outcome = "pass"
        for child in case:
            if child.tag in ("failure", "error"):
                outcome = "fail"
            elif child.tag == "skipped":
                outcome = "skipped"
        results[test].append(outcome)
    return results


def problems(trace: Trace, results: dict[str, list[str]]) -> list[str]:
    """Return every reason the trace is incomplete; an empty list means complete."""
    found = list(trace.unknown_tags)
    for req in trace.requirements:
        if not trace.implemented_by.get(req):
            found.append(f"{req} has no implementation (no 'Implements: {req}' tag)")
        if not trace.verified_by.get(req):
            found.append(f"{req} has no test (no 'Verifies: {req}' tag)")
        for test in trace.verified_by.get(req, []):
            outcome = _outcome(results.get(test, []))
            if outcome != "pass":
                found.append(f"{req}: {test} {outcome}")
    return found


def _outcome(cases: list[str]) -> str:
    if not cases:
        return "not run"
    if "fail" in cases:
        return "FAILED"
    if "skipped" in cases:
        return "skipped"
    return "pass"


def render(trace: Trace, results: dict[str, list[str]]) -> str:
    """Return the traceability matrix as Markdown."""
    passing = sum(_verified(trace, results, req) for req in trace.requirements)
    lines = [
        "# Control layer: traceability matrix",
        "",
        "Generated by [`tools/traceability.py`](../../tools/traceability.py) from",
        "[the requirements](requirements.md), the `Implements:` tags in the Python and VHDL",
        "source, the `Verifies:` tags in the tests, and a full test run (pytest for",
        "Python, cocotb with GHDL for `hdl.tests`). Do not edit by hand;",
        "CI fails if this file is out of date.",
        "",
        f"**{len(trace.requirements)} requirements, {passing} verified by passing tests.**",
        "",
        "| Requirement | Implemented in | Verified by | Result |",
        "|---|---|---|---|",
    ]
    for req in trace.requirements:
        implemented = "<br>".join(f"`{w}`" for w in trace.implemented_by.get(req, [])) or "—"
        tests = trace.verified_by.get(req, [])
        verified = "<br>".join(f"`{t}`" + _case_note(results.get(t, [])) for t in tests) or "—"
        outcome = "pass" if _verified(trace, results, req) else "**not verified**"
        lines.append(f"| {req} | {implemented} | {verified} | {outcome} |")
    return "\n".join(lines) + "\n"


def _verified(trace: Trace, results: dict[str, list[str]], req: str) -> bool:
    """True if the requirement has at least one test and every one of them passed."""
    tests = trace.verified_by.get(req, [])
    return bool(tests) and all(_outcome(results.get(t, [])) == "pass" for t in tests)


def _case_note(cases: list[str]) -> str:
    return f" ({len(cases)} cases)" if len(cases) > 1 else ""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "results", type=Path, nargs="+", help="JUnit XML files that together cover every test"
    )
    parser.add_argument("--check", action="store_true", help="verify only; write nothing")
    args = parser.parse_args(argv)

    trace = collect(REQUIREMENTS, SOURCE_DIRS, TEST_DIRS, ROOT)
    results = read_results(*args.results)
    matrix = render(trace, results)
    found = problems(trace, results)
    if args.check:
        if not MATRIX.exists() or MATRIX.read_text(encoding="utf-8") != matrix:
            found.append(
                f"{MATRIX.relative_to(ROOT)} is out of date: run this script without --check"
            )
    else:
        MATRIX.write_text(matrix, encoding="utf-8")
    for problem in found:
        print(f"traceability: {problem}", file=sys.stderr)
    print(
        f"traceability: {len(trace.requirements)} requirements, {len(found)} problem(s)",
        file=sys.stderr,
    )
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
