"""Gate matrices: each must be unitary, and the well-known identities must hold."""

import numpy as np
import pytest

from decoherence_lab import gates

FIXED_GATES = {
    "I2": gates.I2,
    "X": gates.X,
    "Y": gates.Y,
    "Z": gates.Z,
    "H": gates.H,
    "S": gates.S,
    "T": gates.T,
    "CNOT": gates.CNOT,
    "CZ": gates.CZ,
}
ROTATIONS = {
    "rx": gates.rx(0.7),
    "ry": gates.ry(-1.3),
    "rz": gates.rz(2.1),
    "u": gates.u(0.4, 1.1, -0.6),
}


@pytest.mark.parametrize("name", [*FIXED_GATES, *ROTATIONS])
def test_every_gate_is_unitary(name: str) -> None:
    gate = {**FIXED_GATES, **ROTATIONS}[name]
    identity = np.eye(gate.shape[0])
    np.testing.assert_allclose(gate.conj().T @ gate, identity, atol=1e-12)


def test_hadamard_is_its_own_inverse() -> None:
    np.testing.assert_allclose(gates.H @ gates.H, gates.I2, atol=1e-12)


def test_phase_gate_ladder_t_squared_is_s_and_s_squared_is_z() -> None:
    np.testing.assert_allclose(gates.T @ gates.T, gates.S, atol=1e-12)
    np.testing.assert_allclose(gates.S @ gates.S, gates.Z, atol=1e-12)


def test_hzh_equals_x() -> None:
    np.testing.assert_allclose(gates.H @ gates.Z @ gates.H, gates.X, atol=1e-12)


def test_general_rotation_reproduces_named_gates() -> None:
    np.testing.assert_allclose(gates.u(np.pi, 0, np.pi), gates.X, atol=1e-12)
    np.testing.assert_allclose(gates.u(np.pi / 2, 0, np.pi), gates.H, atol=1e-12)


def test_rx_by_pi_is_x_up_to_global_phase() -> None:
    np.testing.assert_allclose(gates.rx(np.pi), -1j * gates.X, atol=1e-12)


def test_zero_angle_rotations_are_the_identity() -> None:
    for rotation in (gates.rx, gates.ry, gates.rz):
        np.testing.assert_allclose(rotation(0.0), gates.I2, atol=1e-12)


def test_gate_constants_cannot_be_edited_in_place() -> None:
    with pytest.raises(ValueError, match="read-only"):
        gates.X[0, 0] = 1
