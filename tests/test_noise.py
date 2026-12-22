"""Ideal and noisy runs on Aer. Everything is a local simulation with fixed seeds."""

import pytest

from decoherence_lab import noise
from decoherence_lab.circuits import bell
from decoherence_lab.grover import grover_circuit
from decoherence_lab.metrics import success_probability
from decoherence_lab.qiskit_bridge import to_qiskit

SHOTS = 4000
GROVER = grover_circuit(3, 0b101)
NO_NOISE = {"one_qubit_error": 0.0, "two_qubit_error": 0.0, "readout_error": 0.0}


def grover_success(run: noise.Run) -> float:
    return success_probability(run.counts, "101")


def test_ideal_bell_run_gives_only_00_and_11() -> None:
    run = noise.run_ideal(bell(), SHOTS, seed=1)
    assert set(run.counts) == {"00", "11"}
    assert sum(run.counts.values()) == run.shots == SHOTS
    assert run.label == "ideal (Aer)"


def test_runs_are_reproducible_with_a_seed() -> None:
    assert noise.run_ideal(bell(), SHOTS, seed=1) == noise.run_ideal(bell(), SHOTS, seed=1)
    assert noise.run_ideal(bell(), SHOTS, seed=1) != noise.run_ideal(bell(), SHOTS, seed=2)


def test_ideal_grover_run_matches_theory_within_shot_noise() -> None:
    # 121/128 = 0.9453; standard deviation at 4000 shots is 0.0036; allow 5 sigma.
    assert grover_success(noise.run_ideal(GROVER, SHOTS, seed=1)) == pytest.approx(
        121 / 128, abs=0.018
    )


def test_custom_model_with_zero_error_rates_is_noiseless() -> None:
    run = noise.run_custom_noise(bell(), SHOTS, seed=1, **NO_NOISE)
    assert set(run.counts) == {"00", "11"}


def test_readout_error_alone_produces_the_expected_wrong_answers() -> None:
    run = noise.run_custom_noise(bell(), SHOTS, seed=1, **{**NO_NOISE, "readout_error": 0.1})
    wrong = (run.counts.get("01", 0) + run.counts.get("10", 0)) / SHOTS
    # Exactly one of the two bits flips: 2 * 0.1 * 0.9 = 0.18. Sigma is 0.006.
    assert wrong == pytest.approx(0.18, abs=0.03)


def test_more_gate_error_means_lower_success() -> None:
    def success(two_qubit_error: float) -> float:
        run = noise.run_custom_noise(
            GROVER, SHOTS, seed=1, **{**NO_NOISE, "two_qubit_error": two_qubit_error}
        )
        return grover_success(run)

    none, some, lots = success(0.0), success(0.01), success(0.05)
    assert none > some + 0.05
    assert some > lots + 0.2


def test_custom_model_transpiles_to_its_native_gates() -> None:
    run = noise.run_custom_noise(GROVER, SHOTS, seed=1, **NO_NOISE)
    # Four 3-qubit sign flips, each needing several cx gates.
    assert run.two_qubit_gates > 4
    assert run.depth > len(GROVER.operations) / 3


def test_device_noise_model_lowers_success_and_lengthens_the_circuit() -> None:
    ideal = noise.run_ideal(GROVER, SHOTS, seed=1)
    device = noise.run_fake_backend(GROVER, "FakeManilaV2", SHOTS, seed=1)
    assert device.label == "noise model: fake_manila"
    assert sum(device.counts.values()) == SHOTS
    assert grover_success(device) < grover_success(ideal) - 0.1
    # Still far better than the 1-in-8 chance of a blind guess.
    assert grover_success(device) > 0.3
    assert device.two_qubit_gates > ideal.two_qubit_gates
    assert device.depth > ideal.depth


def test_two_qubit_gate_count_ignores_single_qubit_gates_and_barriers() -> None:
    qc = to_qiskit(bell(), measure=True)  # h, cx, barrier, 2 measurements
    assert noise.two_qubit_gate_count(qc) == 1


def test_invalid_arguments_are_rejected() -> None:
    with pytest.raises(ValueError, match="unknown fake backend"):
        noise.run_fake_backend(bell(), "NotABackend", SHOTS, seed=1)
    with pytest.raises(ValueError, match="unknown fake backend"):
        noise.fake_backend("fake_provider")
    with pytest.raises(ValueError, match="two_qubit_error must be between 0 and 1"):
        noise.run_custom_noise(bell(), SHOTS, seed=1, **{**NO_NOISE, "two_qubit_error": 1.5})
    with pytest.raises(ValueError, match="shots"):
        noise.run_ideal(bell(), 0, seed=1)
