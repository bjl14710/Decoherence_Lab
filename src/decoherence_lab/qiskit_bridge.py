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
        if op.name == "mcz":
            _add_mcz(qc, op.qubits)
        elif op.name in _SAME_NAME:
            getattr(qc, op.name)(*op.params, *op.qubits)
        else:
            raise ValueError(f"no Qiskit equivalent known for gate {op.name!r}")
    if measure:
        qc.measure_all()
    return qc


def _add_mcz(qc: QuantumCircuit, qubits: tuple[int, ...]) -> None:
    """Add a multi-controlled Z built from gates Qiskit can transpile.

    Z on the target equals H, X, H, so a Z controlled on the other qubits is
    H, multi-controlled X, H. Which qubit is called the target does not
    matter: the gate only touches the all-ones amplitude.
    """
    *controls, target = qubits
    if not controls:
        qc.z(target)
    elif len(controls) == 1:
        qc.cz(controls[0], target)
    else:
        qc.h(target)
        qc.mcx(controls, target)
        qc.h(target)
