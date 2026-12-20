"""Smoke tests for the Streamlit app, run headlessly with Streamlit's own test harness."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from decoherence_lab import results
from decoherence_lab.circuits import CircuitSpec

APP = str(Path(__file__).parents[1] / "app" / "main.py")


@pytest.fixture(autouse=True)
def results_dir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    """Point the app at an empty results directory instead of the repository's."""
    monkeypatch.setenv("DECOHERENCE_LAB_RESULTS", str(tmp_path))
    return tmp_path


@pytest.fixture
def app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    return at


def headers(at: AppTest) -> list[str]:
    return [header.value for header in at.header]


def test_app_opens_on_the_bell_state(app: AppTest) -> None:
    assert headers(app)[:3] == ["1. The circuit", "2. Step through the math", "3. Measure"]
    assert app.subheader[0].value == "start"
    assert len(app.metric) == 0  # no marked item for a Bell state


def test_stepping_to_the_last_gate_of_the_bell_state(app: AppTest) -> None:
    app.slider[0].set_value(2).run()
    assert not app.exception
    assert app.subheader[0].value == "2: cx on q0, q1"


def test_grover_shows_measured_and_exact_success(app: AppTest) -> None:
    app.sidebar.selectbox[0].set_value("Grover's search").run()
    assert not app.exception
    assert "4. Why this many rounds?" in headers(app)
    measured, exact = (metric.value for metric in app.metric)
    assert exact == "94.5%"  # 3 qubits, 2 rounds: 121/128
    assert measured == "94.0%"  # 940 of 1000 shots with seed 1


def test_grover_steps_by_stage_then_by_gate(app: AppTest) -> None:
    app.sidebar.selectbox[0].set_value("Grover's search").run()
    step = next(s for s in app.slider if s.label == "Step")
    assert step.max == 5  # start, superposition, 2 x (oracle, diffuser)
    step.set_value(2).run()
    assert app.subheader[0].value == "oracle 1"

    app.radio[0].set_value("single gate").run()
    assert not app.exception
    step = next(s for s in app.slider if s.label == "Step")
    assert step.max == 35


def test_grover_with_zero_rounds_is_a_blind_guess(app: AppTest) -> None:
    app.sidebar.selectbox[0].set_value("Grover's search").run()
    rounds = next(s for s in app.sidebar.slider if s.label == "Rounds")
    rounds.set_value(0).run()
    assert not app.exception
    assert app.metric[1].value == "12.5%"


def test_ghz_runs_at_every_size(app: AppTest) -> None:
    app.sidebar.selectbox[0].set_value("GHZ state").run()
    for n in (3, 4, 5):
        app.sidebar.slider[0].set_value(n).run()
        assert not app.exception


def test_noise_comparison_is_off_until_asked_for(app: AppTest) -> None:
    assert "5. Ideal vs. noisy" in headers(app)
    assert not any(slider.label.startswith("Readout") for slider in app.slider)


def test_noise_comparison_tabulates_three_runs(app: AppTest) -> None:
    app.sidebar.selectbox[0].set_value("Grover's search").run()
    app.toggle[0].set_value(True).run()
    assert not app.exception
    next(s for s in app.selectbox if s.label == "Device noise model").set_value(
        "FakeManilaV2"
    ).run()
    assert not app.exception
    table = app.dataframe[-1].value
    assert list(table["run"]) == ["ideal (Aer)", "noise model: fake_manila", "custom noise"]
    ideal, device, custom = (float(v.rstrip("%")) for v in table["marked item measured"])
    assert ideal > 90
    assert device < ideal
    assert custom < ideal


def test_without_saved_runs_the_hardware_section_shows_the_command_and_no_data(
    app: AppTest,
) -> None:
    app.sidebar.selectbox[0].set_value("Grover's search").run()
    assert "6. Real hardware" in headers(app)
    assert "No real-hardware run of this exact circuit" in app.info[0].value
    assert app.code[0].value == (
        "uv run decoherence-lab run --circuit grover --qubits 3 --marked 101 --rounds 2 "
        "--backend least_busy --shots 1000"
    )


def test_a_saved_real_run_of_the_same_circuit_is_shown(results_dir: Path) -> None:
    saved = results.RunRecord(
        source=results.REAL_HARDWARE,
        status=results.DONE,
        backend="ibm_test",
        date="2026-12-20T09:30:45+00:00",
        job_id="job-for-the-app-test",
        shots=1000,
        circuit=CircuitSpec.grover(3, 0b101),
        depth=134,
        two_qubit_gates=37,
        seed_transpiler=1,
        versions={},
        counts={"101": 700, "000": 300},
    )
    results.save(saved, results_dir)
    # A rehearsal and a run of a different circuit must both be ignored.
    results.save(
        results.RunRecord(**{**saved.__dict__, "source": results.LOCAL_NOISE_MODEL, "job_id": "x"}),
        results_dir,
    )
    results.save(
        results.RunRecord(
            **{**saved.__dict__, "circuit": CircuitSpec.grover(3, 0b001), "job_id": "y"}
        ),
        results_dir,
    )

    at = AppTest.from_file(APP, default_timeout=60).run()
    at.sidebar.selectbox[0].set_value("Grover's search").run()
    assert not at.exception
    assert len(at.info) == 0
    table = at.dataframe[-1].value
    assert list(table["job ID"]) == ["job-for-the-app-test"]
    assert list(table["marked item measured"]) == ["70.0%"]
    assert list(table["backend"]) == ["ibm_test"]
