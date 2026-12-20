"""State vectors: basis states, gate application, bit order, measurement."""

import numpy as np
import pytest

from decoherence_lab import gates
from decoherence_lab.statevector import (
    apply_gate,
    basis_state,
    bitstring,
    num_qubits,
    probabilities,
    sample,
    zero_state,
)


def test_zero_state_has_all_amplitude_on_index_zero() -> None:
    np.testing.assert_array_equal(zero_state(2), [1, 0, 0, 0])


def test_x_turns_zero_into_one_and_back() -> None:
    one = apply_gate(zero_state(1), gates.X, [0])
    np.testing.assert_array_equal(one, [0, 1])
    np.testing.assert_array_equal(apply_gate(one, gates.X, [0]), [1, 0])


def test_hadamard_on_zero_gives_equal_amplitudes() -> None:
    plus = apply_gate(zero_state(1), gates.H, [0])
    np.testing.assert_allclose(plus, [1 / np.sqrt(2), 1 / np.sqrt(2)])


def test_hadamard_twice_returns_the_original_state() -> None:
    state = apply_gate(zero_state(3), gates.ry(0.3), [1])
    twice = apply_gate(apply_gate(state, gates.H, [2]), gates.H, [2])
    np.testing.assert_allclose(twice, state, atol=1e-12)


@pytest.mark.parametrize(("qubit", "index", "bits"), [(0, 1, "001"), (1, 2, "010"), (2, 4, "100")])
def test_qubit_zero_is_the_least_significant_bit(qubit: int, index: int, bits: str) -> None:
    state = apply_gate(zero_state(3), gates.X, [qubit])
    np.testing.assert_array_equal(state, basis_state(3, index))
    assert bitstring(index, 3) == bits


def test_cnot_flips_the_target_only_when_the_control_is_one() -> None:
    control_off = apply_gate(zero_state(2), gates.CNOT, [0, 1])
    np.testing.assert_array_equal(control_off, basis_state(2, 0b00))
    control_on = apply_gate(basis_state(2, 0b01), gates.CNOT, [0, 1])
    np.testing.assert_array_equal(control_on, basis_state(2, 0b11))


def test_cnot_argument_order_is_control_then_target() -> None:
    # Qubit 1 is 1, qubit 0 is 0. With control=1, target=0 the target flips.
    state = apply_gate(basis_state(2, 0b10), gates.CNOT, [1, 0])
    np.testing.assert_array_equal(state, basis_state(2, 0b11))
    # With control=0 (which is 0) nothing happens.
    state = apply_gate(basis_state(2, 0b10), gates.CNOT, [0, 1])
    np.testing.assert_array_equal(state, basis_state(2, 0b10))


def test_two_qubit_gate_on_non_adjacent_qubits() -> None:
    state = apply_gate(basis_state(3, 0b001), gates.CNOT, [0, 2])
    np.testing.assert_array_equal(state, basis_state(3, 0b101))


def test_gate_application_matches_the_full_kronecker_matrix() -> None:
    """The reshape shortcut must equal the textbook 2**n x 2**n matrix."""
    rng = np.random.default_rng(7)
    state = rng.normal(size=8) + 1j * rng.normal(size=8)
    state /= np.linalg.norm(state)
    gate = gates.u(0.9, 0.2, -1.4)
    # Qubit 1 of 3: identity on qubit 2 (leftmost factor), gate, identity on qubit 0.
    full = np.kron(np.kron(gates.I2, gate), gates.I2)
    np.testing.assert_allclose(apply_gate(state, gate, [1]), full @ state, atol=1e-12)


def test_gates_preserve_normalization() -> None:
    rng = np.random.default_rng(11)
    state = zero_state(4)
    for _ in range(50):
        state = apply_gate(state, gates.u(*rng.uniform(0, 2 * np.pi, 3)), [rng.integers(4)])
        a, b = rng.choice(4, size=2, replace=False)
        state = apply_gate(state, gates.CNOT, [int(a), int(b)])
    assert np.isclose(probabilities(state).sum(), 1.0, atol=1e-12)


def test_apply_gate_does_not_modify_its_input() -> None:
    state = zero_state(2)
    apply_gate(state, gates.X, [0])
    np.testing.assert_array_equal(state, [1, 0, 0, 0])


@pytest.mark.parametrize(
    ("gate", "qubits", "message"),
    [
        (gates.X, [0, 1], "must be 4x4"),
        (gates.CNOT, [0, 0], "distinct"),
        (gates.X, [2], "out of range"),
        (gates.X, [-1], "out of range"),
    ],
)
def test_apply_gate_rejects_bad_arguments(
    gate: gates.Matrix, qubits: list[int], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        apply_gate(zero_state(2), gate, qubits)


def test_num_qubits_rejects_lengths_that_are_not_a_power_of_two() -> None:
    assert num_qubits(zero_state(3)) == 3
    with pytest.raises(ValueError, match="length 2\\*\\*n"):
        num_qubits(np.zeros(6, dtype=np.complex128))


def test_basis_state_rejects_an_index_outside_the_register() -> None:
    with pytest.raises(ValueError, match="out of range"):
        basis_state(2, 4)


def test_probabilities_are_squared_magnitudes() -> None:
    state = np.array([0.6, 0.8j], dtype=np.complex128)
    np.testing.assert_allclose(probabilities(state), [0.36, 0.64])


def test_sampling_a_basis_state_always_gives_that_bitstring() -> None:
    assert sample(basis_state(3, 0b110), shots=100, seed=0) == {"110": 100}


def test_sampling_is_reproducible_with_a_seed_and_counts_add_up() -> None:
    state = apply_gate(zero_state(1), gates.H, [0])
    first = sample(state, shots=1000, seed=42)
    assert first == sample(state, shots=1000, seed=42)
    assert sum(first.values()) == 1000
    assert first != sample(state, shots=1000, seed=43)


def test_sampling_follows_the_probabilities() -> None:
    state = np.array([np.sqrt(0.2), np.sqrt(0.8)], dtype=np.complex128)
    counts = sample(state, shots=100_000, seed=1)
    # Standard deviation of the count is sqrt(N p (1-p)) ~ 126; allow 5 sigma.
    assert abs(counts["1"] - 80_000) < 650


def test_sample_rejects_unnormalized_states_and_zero_shots() -> None:
    with pytest.raises(ValueError, match="not normalized"):
        sample(np.array([1, 1], dtype=np.complex128), shots=10)
    with pytest.raises(ValueError, match="shots"):
        sample(zero_state(1), shots=0)
