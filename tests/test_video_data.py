"""The narrated videos say these numbers out loud, so a change here means a wrong video."""

import sys
from pathlib import Path

import numpy as np
import pytest

from decoherence_lab.statevector import basis_state

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import video_data


def test_phase_video() -> None:
    data = video_data.phase_data()
    assert data["points"]["plus"] == [1, 0, 0]
    assert data["points"]["minus"] == [-1, 0, 0]
    assert data["points"]["plus_i"] == [0, 1, 0]
    chance_of_one = dict(zip(data["angles"], data["fringe"], strict=True))
    assert chance_of_one[0] == 0
    assert chance_of_one[60] == pytest.approx(0.25)
    assert chance_of_one[90] == pytest.approx(0.5)
    assert chance_of_one[180] == 1
    first, second = (path[-1] for path in data["half_pulses"])
    assert first == pytest.approx([0, -1, 0], abs=0.01)
    assert second == pytest.approx([1, 0, 0], abs=0.01)


def test_angle_video() -> None:
    data = video_data.angle_data()
    assert data["degrees"][::2] == pytest.approx([20.7, 62.11, 103.52, 144.93])
    assert data["degrees"][1] == -data["degrees"][0]
    assert data["by_rounds"][:4] == pytest.approx([0.125, 0.781, 0.945, 0.330], abs=1e-3)
    assert data["by_rounds"][6] == pytest.approx(0.9998, abs=1e-4)
    assert data["big_items"] == 1_048_576
    assert data["big_rounds"] == 804


def test_noise_video() -> None:
    data = video_data.noise_data()
    assert data["time_us"][40] == 20  # T1
    assert (1 - data["one"][40][2]) / 2 == pytest.approx(0.37, abs=0.005)
    assert data["plus"][30][0] == pytest.approx(0.37, abs=0.005)  # T2 = 15 us
    decay = np.exp(-np.array(data["time_us"]) / data["t2_us"])
    assert data["average_arrow"] == pytest.approx(decay, abs=0.03)
    assert data["rho_average"] == [[[0.5, 0], [0, 0]], [[0, 0], [0.5, 0]]]
    assert data["grover"]["torino"]["two_qubit_gates"] == 37


def test_error_correction_video() -> None:
    data = video_data.code_data()
    assert [shown["checks"] for (shown,) in data["flip"]] == [[0, 1], [1, 1], [1, 0]]
    clean, flipped = data["turn"]
    assert (clean["chance"], flipped["chance"]) == (0.9, 0.1)
    assert clean["state"] == data["clean"][0]["state"]
    assert data["sign"][0]["checks"] == [0, 0]
    rates = {p: rate for p, rate in data["rates"]}
    assert rates[0.1] == pytest.approx(0.028)
    assert rates[0.01] == pytest.approx(0.000298)
    assert rates[0.5] == 0.5


def test_shor_video() -> None:
    data = video_data.shor_data()
    assert data["powers"][:8] == [1, 7, 4, 13, 1, 7, 4, 13]
    assert data["factors"] == [3, 5]
    for chances in data["after"].values():
        assert np.flatnonzero(chances).tolist() == [0, 4, 8, 12]


@pytest.mark.parametrize("num_qubits", [1, 2, 3, 4])
def test_fourier_circuit_matches_the_definition(num_qubits: int) -> None:
    size = 2**num_qubits
    circuit = video_data.fourier(num_qubits)
    ours = np.array([circuit.final_state(basis_state(num_qubits, x)) for x in range(size)]).T
    x = np.arange(size)
    definition = np.exp(2j * np.pi * np.outer(x, x) / size) / np.sqrt(size)
    ours /= ours[0, 0] / abs(ours[0, 0])  # drop the global phase
    np.testing.assert_allclose(ours, definition, atol=1e-12)
