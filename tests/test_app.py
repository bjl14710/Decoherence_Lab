"""Smoke tests for the Streamlit app, run headlessly with Streamlit's own test harness."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parents[1] / "app" / "main.py")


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
