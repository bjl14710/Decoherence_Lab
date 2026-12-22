"""Cross-check the from-scratch simulator against Qiskit's exact one.

If these agree on random circuits, the gate matrices, the gate application
and the bit order are all right at once.
"""

import subprocess
import sys

import numpy as np
import pytest
from qiskit.circuit.library import (
    CXGate,
    CZGate,
    HGate,
    RXGate,
    RYGate,
    RZGate,
    SGate,
    TGate,
    UGate,
    XGate,
    YGate,
    ZGate,
)
from qiskit.quantum_info import Operator, Statevector

from decoherence_lab import gates
from decoherence_lab.circuit import Circuit
from decoherence_lab.qiskit_bridge import to_qiskit
from decoherence_lab.statevector import sample

MATRIX_PAIRS = {
    "x": (gates.X, XGate()),
    "y": (gates.Y, YGate()),
    "z": (gates.Z, ZGate()),
    "h": (gates.H, HGate()),
    "s": (gates.S, SGate()),
    "t": (gates.T, TGate()),
    "cx": (gates.CNOT, CXGate()),
    "cz": (gates.CZ, CZGate()),
    "rx": (gates.rx(0.37), RXGate(0.37)),
    "ry": (gates.ry(0.37), RYGate(0.37)),
    "rz": (gates.rz(0.37), RZGate(0.37)),
    "u": (gates.u(0.37, 1.2, -0.8), UGate(0.37, 1.2, -0.8)),
}


@pytest.mark.parametrize("name", MATRIX_PAIRS)
def test_gate_matrix_equals_qiskits(name: str) -> None:
    ours, theirs = MATRIX_PAIRS[name]
    np.testing.assert_allclose(ours, Operator(theirs).data, atol=1e-12)


def random_circuit(num_qubits: int, depth: int, seed: int) -> Circuit:
    rng = np.random.default_rng(seed)
    circuit = Circuit(num_qubits)
    one_qubit = ["x", "y", "z", "h", "s", "t", "rx", "ry", "rz", "u"]
    choices = one_qubit if num_qubits == 1 else [*one_qubit, "cx", "cz"]
    for _ in range(depth):
        name = str(rng.choice(choices))
        if name in ("cx", "cz"):
            a, b = (int(q) for q in rng.choice(num_qubits, size=2, replace=False))
            getattr(circuit, name)(a, b)
            continue
        qubit = int(rng.integers(num_qubits))
        angle_count = {"rx": 1, "ry": 1, "rz": 1, "u": 3}.get(name, 0)
        angles = [float(a) for a in rng.uniform(-np.pi, np.pi, angle_count)]
        getattr(circuit, name)(*angles, qubit)
    return circuit


@pytest.mark.parametrize("num_qubits", [1, 2, 3, 4, 5])
@pytest.mark.parametrize("seed", range(10))
def test_random_circuit_matches_qiskit_statevector(num_qubits: int, seed: int) -> None:
    circuit = random_circuit(num_qubits, depth=30, seed=seed)
    expected = Statevector(to_qiskit(circuit)).data
    np.testing.assert_allclose(circuit.final_state(), expected, atol=1e-10)


def test_sampled_bitstrings_use_qiskits_bit_order() -> None:
    circuit = Circuit(3).x(0).x(2)  # qubits 0 and 2 are 1, qubit 1 is 0
    ours = sample(circuit.final_state(), shots=10, seed=0)
    theirs = Statevector(to_qiskit(circuit)).probabilities_dict()
    assert list(ours) == list(theirs) == ["101"]


def test_measure_option_adds_a_measurement_per_qubit() -> None:
    qc = to_qiskit(Circuit(3).h(0), measure=True)
    assert qc.count_ops()["measure"] == 3
    assert qc.num_clbits == 3


def test_bridge_rejects_a_gate_it_does_not_know() -> None:
    circuit = Circuit(1)
    circuit._add("mystery", gates.X, (0,))
    with pytest.raises(ValueError, match="mystery"):
        to_qiskit(circuit)


def test_the_simulator_does_not_import_qiskit() -> None:
    """The from-scratch core must stay NumPy only."""
    code = (
        "import sys, decoherence_lab.circuit, decoherence_lab.statevector;"
        "sys.exit('qiskit' in sys.modules)"
    )
    assert subprocess.run([sys.executable, "-c", code], check=False).returncode == 0
