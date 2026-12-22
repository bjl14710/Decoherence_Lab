"""Quantum gates as plain NumPy matrices.

A gate on ``k`` qubits is a ``2**k x 2**k`` unitary matrix. Applying a gate
means multiplying the state vector by that matrix.

Bit-order convention (the same one Qiskit uses, "little-endian"): when a gate
acts on several qubits, the **first** qubit listed is the **least significant
bit** of the row/column index. For ``CNOT`` applied to ``(control, target)``
the index is ``control + 2 * target``, so the matrix below looks different
from the one in most textbooks, which put the control in the high bit. See
``docs/learning/01-qubits-gates-and-the-state-vector.md``.
"""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

Matrix = NDArray[np.complex128]


def _constant(rows: list[list[complex]]) -> Matrix:
    matrix = np.array(rows, dtype=np.complex128)
    matrix.setflags(write=False)  # shared constants must not be edited in place
    return matrix


_SQRT_HALF = 1 / np.sqrt(2)

I2: Matrix = _constant([[1, 0], [0, 1]])
X: Matrix = _constant([[0, 1], [1, 0]])
Y: Matrix = _constant([[0, -1j], [1j, 0]])
Z: Matrix = _constant([[1, 0], [0, -1]])
H: Matrix = _constant([[_SQRT_HALF, _SQRT_HALF], [_SQRT_HALF, -_SQRT_HALF]])
S: Matrix = _constant([[1, 0], [0, 1j]])
T: Matrix = _constant([[1, 0], [0, np.exp(1j * np.pi / 4)]])

# Two-qubit gates, applied to (control, target). Index = control + 2 * target.
# CNOT flips the target when the control is 1: it swaps index 1 (control=1,
# target=0) with index 3 (control=1, target=1).
CNOT: Matrix = _constant(
    [
        [1, 0, 0, 0],
        [0, 0, 0, 1],
        [0, 0, 1, 0],
        [0, 1, 0, 0],
    ]
)
# CZ flips the sign of the amplitude where both qubits are 1 (index 3).
CZ: Matrix = _constant(
    [
        [1, 0, 0, 0],
        [0, 1, 0, 0],
        [0, 0, 1, 0],
        [0, 0, 0, -1],
    ]
)


def rx(theta: float) -> Matrix:
    """Rotation by ``theta`` radians about the X axis."""
    c, s = np.cos(theta / 2), np.sin(theta / 2)
    return np.array([[c, -1j * s], [-1j * s, c]], dtype=np.complex128)


def ry(theta: float) -> Matrix:
    """Rotation by ``theta`` radians about the Y axis."""
    c, s = np.cos(theta / 2), np.sin(theta / 2)
    return np.array([[c, -s], [s, c]], dtype=np.complex128)


def rz(theta: float) -> Matrix:
    """Rotation by ``theta`` radians about the Z axis."""
    return np.array(
        [[np.exp(-1j * theta / 2), 0], [0, np.exp(1j * theta / 2)]], dtype=np.complex128
    )


def u(theta: float, phi: float, lam: float) -> Matrix:
    """The general single-qubit gate, using the same three angles as Qiskit's ``U``.

    Every single-qubit gate equals ``u`` for some angles, up to a global phase
    (an overall factor that no measurement can detect). For example
    ``u(pi, 0, pi)`` is X and ``u(pi / 2, 0, pi)`` is H.
    """
    c, s = np.cos(theta / 2), np.sin(theta / 2)
    return np.array(
        [
            [c, -np.exp(1j * lam) * s],
            [np.exp(1j * phi) * s, np.exp(1j * (phi + lam)) * c],
        ],
        dtype=np.complex128,
    )


def mcz(num_qubits: int) -> Matrix:
    """Multi-controlled Z: flip the sign of the amplitude where **every** qubit is 1.

    It is the identity matrix with the last diagonal entry set to -1, so
    ``mcz(1)`` is Z and ``mcz(2)`` is CZ. It treats all its qubits alike:
    there is no separate control and target.
    """
    if num_qubits < 1:
        raise ValueError(f"num_qubits must be at least 1, got {num_qubits}")
    matrix = np.eye(2**num_qubits, dtype=np.complex128)
    matrix[-1, -1] = -1
    return matrix
