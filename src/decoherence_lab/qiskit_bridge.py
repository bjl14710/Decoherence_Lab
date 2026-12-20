"""Convert a :class:`~decoherence_lab.circuit.Circuit` into a Qiskit circuit.

This is the only module so far that imports Qiskit. The simulator itself is
NumPy only; Qiskit is used to cross-check it, draw circuits, and (later) run
noise models and real hardware. Install it with the ``qiskit`` extra.
"""

from __future__ import annotations

from qiskit import QuantumCircuit

from decoherence_lab.circuit import Circuit

# Gates whose QuantumCircuit method has the same name and the same argument
# order as ours: angles first, then qubits.
_SAME_NAME = frozenset({"x", "y", "z", "h", "s", "t", "rx", "ry", "rz", "u", "cx", "cz"})


def to_qiskit(circuit: Circuit, *, measure: bool = False) -> QuantumCircuit:
    """Return the Qiskit circuit with the same gates on the same qubits.

    Both sides use the same bit order, so qubit ``q`` here is qubit ``q``
    there and no reordering is needed. With ``measure=True`` every qubit is
    measured at the end, which is what samplers and real devices need.
    """
    qc = QuantumCircuit(circuit.num_qubits)
    for op in circuit.operations:
        if op.name not in _SAME_NAME:
            raise ValueError(f"no Qiskit equivalent known for gate {op.name!r}")
        getattr(qc, op.name)(*op.params, *op.qubits)
    if measure:
        qc.measure_all()
    return qc
