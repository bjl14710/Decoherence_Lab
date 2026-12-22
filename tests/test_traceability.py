"""The traceability tool: requirement → code → tests → result."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import traceability

REQUIREMENTS = """\
| ID | Requirement |
|---|---|
| CTL-ABC-001 | The first thing. |
| CTL-ABC-002 | The second thing. |
"""


def _project(tmp_path: Path, source: str, tests: str) -> traceability.Trace:
    (tmp_path / "requirements.md").write_text(REQUIREMENTS)
    (tmp_path / "src").mkdir()
    (tmp_path / "src/model.py").write_text(source)
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests/test_model.py").write_text(tests)
    return traceability.collect(
        tmp_path / "requirements.md", [tmp_path / "src"], [tmp_path / "tests"], tmp_path
    )


def _results(tmp_path: Path, cases: str) -> dict[str, list[str]]:
    path = tmp_path / "results.xml"
    path.write_text(f"<testsuites><testsuite>{cases}</testsuite></testsuites>")
    return traceability.read_results(path)


SOURCE = '''
def first():
    """Implements: CTL-ABC-001"""

class Thing:
    def second(self):
        """Implements: CTL-ABC-002"""
'''

TESTS = '''
def test_one():
    """Verifies: CTL-ABC-001"""

def test_two():
    """Verifies: CTL-ABC-001, CTL-ABC-002"""
'''

PASSING = (
    '<testcase classname="tests.test_model" name="test_one"/>'
    '<testcase classname="tests.test_model" name="test_two[a]"/>'
    '<testcase classname="tests.test_model" name="test_two[b]"/>'
)


def test_complete_trace_has_no_problems(tmp_path: Path) -> None:
    trace = _project(tmp_path, SOURCE, TESTS)
    results = _results(tmp_path, PASSING)
    assert traceability.problems(trace, results) == []
    assert trace.implemented_by["CTL-ABC-002"] == ["src/model.py: Thing.second"]
    assert trace.verified_by["CTL-ABC-002"] == ["tests.test_model.test_two"]
    matrix = traceability.render(trace, results)
    assert "**2 requirements, 2 verified by passing tests.**" in matrix
    assert "`tests.test_model.test_two` (2 cases)" in matrix


def test_requirement_without_a_test_is_reported(tmp_path: Path) -> None:
    trace = _project(tmp_path, SOURCE, 'def test_one():\n    """Verifies: CTL-ABC-001"""\n')
    found = traceability.problems(trace, _results(tmp_path, PASSING))
    assert found == ["CTL-ABC-002 has no test (no 'Verifies: CTL-ABC-002' tag)"]


def test_requirement_without_an_implementation_is_reported(tmp_path: Path) -> None:
    trace = _project(tmp_path, 'def first():\n    """Implements: CTL-ABC-001"""\n', TESTS)
    found = traceability.problems(trace, _results(tmp_path, PASSING))
    assert found == ["CTL-ABC-002 has no implementation (no 'Implements: CTL-ABC-002' tag)"]


def test_unknown_id_is_reported(tmp_path: Path) -> None:
    tests = TESTS + 'def test_three():\n    """Verifies: CTL-ABC-009"""\n'
    trace = _project(tmp_path, SOURCE, tests)
    found = traceability.problems(trace, _results(tmp_path, PASSING))
    assert found == ["tests.test_model.test_three names unknown CTL-ABC-009"]


@pytest.mark.parametrize(
    ("cases", "outcome"),
    [
        (
            PASSING.replace('name="test_two[b]"/>', 'name="test_two[b]"><failure/></testcase>'),
            "FAILED",
        ),
        (PASSING.replace('name="test_one"/>', 'name="test_one"><skipped/></testcase>'), "skipped"),
        (
            PASSING.replace('<testcase classname="tests.test_model" name="test_one"/>', ""),
            "not run",
        ),
    ],
)
def test_test_that_did_not_pass_is_reported(tmp_path: Path, cases: str, outcome: str) -> None:
    trace = _project(tmp_path, SOURCE, TESTS)
    found = traceability.problems(trace, _results(tmp_path, cases))
    assert found
    assert all(outcome in problem for problem in found)
    assert "**not verified**" in traceability.render(trace, _results(tmp_path, cases))


def test_duplicate_requirement_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "requirements.md"
    path.write_text(REQUIREMENTS + "| CTL-ABC-001 | Again. |\n")
    with pytest.raises(ValueError, match="twice"):
        traceability.read_requirements(path)


def test_vhdl_comments_and_a_second_results_file_are_read(tmp_path: Path) -> None:
    """HDL blocks tag requirements in comments; their results come from cocotb's own file."""
    (tmp_path / "hdl/rtl").mkdir(parents=True)
    (tmp_path / "hdl/rtl/block.vhd").write_text(
        "-- A block.\n-- Implements: CTL-ABC-001,\n--   CTL-ABC-002\nlibrary ieee;\n"
        "entity my_block is\nend entity my_block;\n"
    )
    (tmp_path / "hdl/tests").mkdir()
    (tmp_path / "hdl/tests/test_block.py").write_text(
        'async def runs(dut):\n    """Verifies: CTL-ABC-001, CTL-ABC-002"""\n'
    )
    (tmp_path / "requirements.md").write_text(REQUIREMENTS)
    trace = traceability.collect(
        tmp_path / "requirements.md", [tmp_path / "hdl/rtl"], [tmp_path / "hdl/tests"], tmp_path
    )
    assert trace.implemented_by["CTL-ABC-002"] == ["hdl/rtl/block.vhd: my_block"]

    python_xml, hdl_xml = tmp_path / "python.xml", tmp_path / "hdl.xml"
    python_xml.write_text(f"<testsuites><testsuite>{PASSING}</testsuite></testsuites>")
    case = '<testcase classname="hdl.tests.test_block" name="runs"/>'
    hdl_xml.write_text(f"<testsuites><testsuite>{case}</testsuite></testsuites>")
    assert traceability.problems(trace, traceability.read_results(python_xml, hdl_xml)) == []
    # Without the HDL results, the HDL tests count as not run.
    missing = traceability.problems(trace, traceability.read_results(python_xml))
    assert missing == [
        "CTL-ABC-001: hdl.tests.test_block.runs not run",
        "CTL-ABC-002: hdl.tests.test_block.runs not run",
    ]
