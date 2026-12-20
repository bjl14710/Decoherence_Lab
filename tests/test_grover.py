"""Grover's search: the simulated success probability must equal the theory."""

import math

import numpy as np
import pytest
from qiskit.quantum_info import Statevector

from decoherence_lab import gates
from decoherence_lab.circuit import Circuit
from decoherence_lab.grover import grover_circuit, optimal_iterations, success_probability
from decoherence_lab.qiskit_bridge import to_qiskit
from decoherence_lab.statevector import basis_state, probabilities, sample


def marked_probability(num_qubits: int, marked: int, iterations: int | None = None) -> float:
    state = grover_circuit(num_qubits, marked, iterations).final_state()
    return float(probabilities(state)[marked])


@pytest.mark.parametrize(("num_qubits", "expected"), [(2, 1), (3, 2), (4, 3), (5, 4)])
def test_optimal_iteration_count(num_qubits: int, expected: int) -> None:
    assert optimal_iterations(num_qubits) == expected


@pytest.mark.parametrize("marked", range(4))
def test_two_qubits_find_any_marked_item_with_certainty_after_one_round(marked: int) -> None:
    assert marked_probability(2, marked) == pytest.approx(1.0, abs=1e-12)


def test_theoretical_success_probability_has_the_known_closed_forms() -> None:
    assert success_probability(2, 1) == pytest.approx(1.0)
    assert success_probability(3, 2) == pytest.approx(121 / 128)  # 0.9453125
    assert success_probability(4, 3) == pytest.approx(0.9613189697265625)
    assert success_probability(3, 0) == pytest.approx(1 / 8)  # no rounds: a blind guess


@pytest.mark.parametrize("marked", range(8))
def test_three_qubits_match_theory_for_every_marked_item(marked: int) -> None:
    assert marked_probability(3, marked) == pytest.approx(121 / 128, abs=1e-12)


@pytest.mark.parametrize("marked", [0, 5, 10, 15])
def test_four_qubits_match_theory(marked: int) -> None:
    assert marked_probability(4, marked) == pytest.approx(success_probability(4, 3), abs=1e-12)


@pytest.mark.parametrize("iterations", range(7))
def test_simulation_matches_theory_for_any_number_of_rounds(iterations: int) -> None:
    simulated = marked_probability(3, 5, iterations)
    assert simulated == pytest.approx(success_probability(3, iterations), abs=1e-12)


def test_too_many_rounds_overshoot() -> None:
    assert marked_probability(3, 5, 3) < marked_probability(3, 5, 2)
    assert marked_probability(3, 5, 4) < 0.02


def test_unmarked_items_share_the_remaining_probability_equally() -> None:
    probs = probabilities(grover_circuit(3, 5).final_state())
    unmarked = np.delete(probs, 5)
    np.testing.assert_allclose(unmarked, (1 - 121 / 128) / 7, atol=1e-12)


def test_stage_trace_shows_the_oracle_and_diffuser_at_work() -> None:
    stages = grover_circuit(2, 0b11).run_stages()
    assert [label for label, _ in stages] == ["start", "superposition", "oracle 1", "diffuser 1"]
    states = dict(stages)
    np.testing.assert_allclose(states["superposition"], [0.5, 0.5, 0.5, 0.5], atol=1e-12)
    # The oracle only flips the sign of the marked amplitude.
    np.testing.assert_allclose(states["oracle 1"], [0.5, 0.5, 0.5, -0.5], atol=1e-12)
    # The circuit's diffuser carries an overall factor of -1 (a global phase).
    np.testing.assert_allclose(states["diffuser 1"], -basis_state(2, 0b11), atol=1e-12)


def test_stage_trace_for_three_qubits_has_one_entry_per_stage() -> None:
    labels = [label for label, _ in grover_circuit(3, 1).run_stages()]
    assert labels == ["start", "superposition", "oracle 1", "diffuser 1", "oracle 2", "diffuser 2"]


def test_zero_rounds_leaves_the_uniform_superposition() -> None:
    probs = probabilities(grover_circuit(3, 5, iterations=0).final_state())
    np.testing.assert_allclose(probs, 1 / 8, atol=1e-12)


def test_sampling_returns_mostly_the_marked_item() -> None:
    counts = sample(grover_circuit(3, 0b101).final_state(), shots=2000, seed=5)
    # Expected 2000 * 0.9453 = 1891; standard deviation ~10; allow 5 sigma.
    assert abs(counts["101"] - 1891) < 51


@pytest.mark.parametrize(("num_qubits", "marked"), [(2, 1), (3, 6), (4, 9)])
def test_qiskit_agrees_including_the_multi_controlled_z(num_qubits: int, marked: int) -> None:
    circuit = grover_circuit(num_qubits, marked)
    expected = Statevector(to_qiskit(circuit)).data
    np.testing.assert_allclose(circuit.final_state(), expected, atol=1e-10)


def test_mcz_is_z_on_one_qubit_and_cz_on_two() -> None:
    np.testing.assert_array_equal(gates.mcz(1), gates.Z)
    np.testing.assert_array_equal(gates.mcz(2), gates.CZ)
    np.testing.assert_array_equal(np.diag(gates.mcz(3)), [1, 1, 1, 1, 1, 1, 1, -1])


@pytest.mark.parametrize("num_qubits", [1, 2, 3])
def test_bridge_converts_mcz_of_every_size(num_qubits: int) -> None:
    circuit = Circuit(num_qubits)
    for q in range(num_qubits):
        circuit.h(q)
    circuit.mcz(*range(num_qubits))
    expected = Statevector(to_qiskit(circuit)).data
    np.testing.assert_allclose(circuit.final_state(), expected, atol=1e-12)


def test_run_stages_groups_consecutive_gates_with_the_same_label() -> None:
    circuit = Circuit(1).stage("a").h(0).h(0).stage("b").x(0)
    stages = circuit.run_stages()
    assert [label for label, _ in stages] == ["start", "a", "b"]
    np.testing.assert_allclose(stages[1][1], [1, 0], atol=1e-12)  # H then H
    np.testing.assert_allclose(stages[2][1], [0, 1], atol=1e-12)


def test_invalid_arguments_are_rejected() -> None:
    with pytest.raises(ValueError, match="at least 2 qubits"):
        grover_circuit(1, 0)
    with pytest.raises(ValueError, match="out of range"):
        grover_circuit(2, 4)
    with pytest.raises(ValueError, match="negative"):
        grover_circuit(2, 0, iterations=-1)
    with pytest.raises(ValueError, match="negative"):
        success_probability(2, -1)
    with pytest.raises(ValueError, match="at least 1"):
        gates.mcz(0)


def test_rotation_picture_each_round_turns_the_state_by_two_theta() -> None:
    """The marked amplitude after k rounds is sin((2k+1) theta), up to sign."""
    theta = math.asin(1 / math.sqrt(8))
    for k in range(4):
        amplitude = grover_circuit(3, 2, k).final_state()[2]
        assert abs(amplitude) == pytest.approx(abs(math.sin((2 * k + 1) * theta)), abs=1e-12)
