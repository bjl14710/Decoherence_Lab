"""Ready-made example circuits."""

from __future__ import annotations

from decoherence_lab.circuit import Circuit


def bell() -> Circuit:
    """Two entangled qubits: measures ``00`` or ``11``, each half the time."""
    return Circuit(2).h(0).cx(0, 1)


def ghz(num_qubits: int) -> Circuit:
    """The Bell state extended to n qubits: all zeros or all ones, each half the time."""
    if num_qubits < 2:
        raise ValueError(f"a GHZ state needs at least 2 qubits, got {num_qubits}")
    circuit = Circuit(num_qubits).h(0)
    for q in range(num_qubits - 1):
        circuit.cx(q, q + 1)
    return circuit
