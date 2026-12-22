"""The circuit builder: Bell and GHZ states, and the per-step trace."""

import numpy as np
import pytest

from decoherence_lab.circuit import Circuit
from decoherence_lab.statevector import basis_state, probabilities, sample


def test_bell_state_is_half_00_and_half_11() -> None:
    state = Circuit(2).h(0).cx(0, 1).final_state()
    np.testing.assert_allclose(probabilities(state), [0.5, 0, 0, 0.5], atol=1e-12)


def test_bell_state_only_ever_measures_00_or_11() -> None:
    counts = sample(Circuit(2).h(0).cx(0, 1).final_state(), shots=2000, seed=3)
    assert set(counts) == {"00", "11"}
    # Standard deviation is sqrt(2000 * 0.25) ~ 22; allow 5 sigma.
    assert abs(counts["00"] - 1000) < 112


@pytest.mark.parametrize("n", [3, 4, 5])
def test_ghz_state_is_half_all_zeros_and_half_all_ones(n: int) -> None:
    circuit = Circuit(n).h(0)
    for q in range(n - 1):
        circuit.cx(q, q + 1)
    expected = np.zeros(2**n)
    expected[0] = expected[-1] = 0.5
    np.testing.assert_allclose(probabilities(circuit.final_state()), expected, atol=1e-12)


def test_run_records_the_state_after_every_gate() -> None:
    states = Circuit(2).h(0).cx(0, 1).run()
    assert len(states) == 3
    r = 1 / np.sqrt(2)
    np.testing.assert_allclose(states[0], [1, 0, 0, 0])
    np.testing.assert_allclose(states[1], [r, r, 0, 0])  # H on qubit 0
    np.testing.assert_allclose(states[2], [r, 0, 0, r])  # then CNOT


def test_run_starts_from_a_given_state_without_modifying_it() -> None:
    initial = basis_state(2, 0b01)
    final = Circuit(2).cx(0, 1).final_state(initial)
    np.testing.assert_array_equal(final, basis_state(2, 0b11))
    np.testing.assert_array_equal(initial, basis_state(2, 0b01))


def test_empty_circuit_returns_only_the_initial_state() -> None:
    states = Circuit(1).run()
    assert len(states) == 1
    np.testing.assert_array_equal(states[0], [1, 0])


def test_operations_describe_themselves() -> None:
    circuit = Circuit(2).h(0).rx(0.5, 1).cx(0, 1)
    assert [str(op) for op in circuit.operations] == ["h on q0", "rx(0.5) on q1", "cx on q0, q1"]


def test_circuit_rejects_bad_qubits_and_bad_initial_states() -> None:
    with pytest.raises(ValueError, match="at least 1"):
        Circuit(0)
    with pytest.raises(ValueError, match="out of range"):
        Circuit(2).h(2)
    with pytest.raises(ValueError, match="distinct"):
        Circuit(2).cx(1, 1)
    with pytest.raises(ValueError, match="initial state has 1 qubits"):
        Circuit(2).run(basis_state(1, 0))
