"""An n-qubit state as a complex vector of length ``2**n``, and operations on it.

Bit-order convention (same as Qiskit, "little-endian"): qubit 0 is the
**least significant bit** of the index. The amplitude at index ``i`` belongs
to the basis state whose qubit ``q`` has value ``(i >> q) & 1``. Written as a
bitstring, qubit 0 is the **rightmost** character: for 3 qubits, index 1 is
``"001"`` (only qubit 0 is 1) and index 4 is ``"100"`` (only qubit 2 is 1).
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
from numpy.typing import NDArray

from decoherence_lab.gates import Matrix

State = NDArray[np.complex128]


def zero_state(num_qubits: int) -> State:
    """Return ``|00...0>``: amplitude 1 at index 0 and 0 everywhere else."""
    return basis_state(num_qubits, 0)


def basis_state(num_qubits: int, index: int) -> State:
    """Return the state with amplitude 1 at ``index`` and 0 everywhere else."""
    if num_qubits < 1:
        raise ValueError(f"num_qubits must be at least 1, got {num_qubits}")
    size = 2**num_qubits
    if not 0 <= index < size:
        raise ValueError(f"index {index} is out of range for {num_qubits} qubits")
    state = np.zeros(size, dtype=np.complex128)
    state[index] = 1
    return state


def num_qubits(state: State) -> int:
    """Return n for a state of length ``2**n``."""
    n = state.size.bit_length() - 1
    if state.ndim != 1 or n < 1 or 2**n != state.size:
        raise ValueError(f"a state must be a vector of length 2**n, got shape {state.shape}")
    return n


def apply_gate(state: State, gate: Matrix, qubits: Sequence[int]) -> State:
    """Apply a k-qubit ``gate`` to the listed ``qubits`` and return the new state.

    The full ``2**n x 2**n`` matrix is never built. Instead the state is viewed
    as an n-dimensional array with one axis of length 2 per qubit, and the gate
    is contracted against only the axes of the qubits it acts on. The cost is
    proportional to ``2**n`` instead of ``4**n``.

    ``qubits[0]`` is the least significant bit of the gate's own index, so
    ``apply_gate(state, CNOT, (control, target))``.
    """
    n = num_qubits(state)
    k = len(qubits)
    if gate.shape != (2**k, 2**k):
        raise ValueError(f"a gate on {k} qubit(s) must be {2**k}x{2**k}, got {gate.shape}")
    if len(set(qubits)) != k:
        raise ValueError(f"qubits must be distinct, got {tuple(qubits)}")
    if any(not 0 <= q < n for q in qubits):
        raise ValueError(f"qubits {tuple(qubits)} are out of range for {n} qubits")

    # reshape() puts the most significant bit on axis 0, so qubit q is axis n-1-q.
    tensor = state.reshape((2,) * n)
    # The gate becomes a tensor with k output axes then k input axes, each
    # group ordered most significant first: that is qubits[-1] ... qubits[0].
    gate_tensor = gate.reshape((2,) * (2 * k))
    axes = [n - 1 - q for q in reversed(qubits)]

    # Sum over the gate's input axes and the state's matching qubit axes...
    result = np.tensordot(gate_tensor, tensor, axes=(list(range(k, 2 * k)), axes))
    # ...which leaves the gate's output axes in front. Put them back in place.
    result = np.moveaxis(result, list(range(k)), axes)
    return np.ascontiguousarray(result).reshape(-1)


def probabilities(state: State) -> NDArray[np.float64]:
    """Return the chance of measuring each basis state: ``|amplitude|**2``."""
    probs: NDArray[np.float64] = np.abs(state) ** 2
    return probs


def bitstring(index: int, num_qubits: int) -> str:
    """Write ``index`` as a bitstring with qubit 0 as the rightmost character."""
    return format(index, f"0{num_qubits}b")


def sample(
    state: State, shots: int, seed: int | np.random.Generator | None = None
) -> dict[str, int]:
    """Simulate measuring every qubit ``shots`` times.

    Returns how often each bitstring came up, leaving out bitstrings that never
    did. Pass an integer ``seed`` to get the same counts on every call.
    """
    if shots < 1:
        raise ValueError(f"shots must be at least 1, got {shots}")
    n = num_qubits(state)
    probs = probabilities(state)
    total = float(probs.sum())
    if not np.isclose(total, 1.0):
        raise ValueError(f"state is not normalized: probabilities sum to {total}")
    rng = np.random.default_rng(seed)
    counts = rng.multinomial(shots, probs / total)
    return {bitstring(i, n): int(c) for i, c in enumerate(counts) if c > 0}
