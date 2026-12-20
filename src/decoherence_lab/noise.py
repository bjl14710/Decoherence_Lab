"""Run a circuit on Qiskit Aer: ideal, with a real device's noise model, or with a simple one.

All three are local simulations. Nothing here contacts IBM. The "fake"
backends ship inside ``qiskit-ibm-runtime`` as snapshots of real devices:
their native gates, which qubits are wired together, and measured error rates.

Needs the ``qiskit`` extra.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from qiskit import QuantumCircuit
from qiskit.transpiler import generate_preset_pass_manager
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, ReadoutError, depolarizing_error
from qiskit_ibm_runtime import fake_provider

from decoherence_lab.circuit import Circuit
from decoherence_lab.qiskit_bridge import to_qiskit

# Native gates of the simple custom model. rz is left error-free because IBM
# devices do it by adjusting the timing of later pulses, not with a pulse.
CUSTOM_BASIS_GATES = ["rz", "sx", "x", "cx"]


@dataclass(frozen=True)
class Run:
    """The outcome of running one circuit once, plus what was actually executed."""

    label: str
    counts: dict[str, int]
    shots: int
    depth: int  # layers of gates in the circuit as executed, after transpiling
    two_qubit_gates: int  # gates on two or more qubits in the circuit as executed


def run_ideal(circuit: Circuit, shots: int, seed: int) -> Run:
    """Sample the circuit on a noiseless simulator. Differences from exact are shot noise."""
    return _transpile_and_run(circuit, AerSimulator(), "ideal (Aer)", shots, seed)


def run_fake_backend(circuit: Circuit, backend_name: str, shots: int, seed: int) -> Run:
    """Simulate the circuit as it would run on a real device.

    The circuit is transpiled to the device's native gates and wiring, then
    simulated with noise built from the device's recorded error rates.
    ``backend_name`` is a class in ``qiskit_ibm_runtime.fake_provider``, for
    example ``"FakeTorino"``.
    """
    backend = fake_backend(backend_name)
    simulator = AerSimulator.from_backend(backend)
    return _transpile_and_run(circuit, simulator, f"noise model: {backend.name}", shots, seed)


def run_custom_noise(
    circuit: Circuit,
    shots: int,
    seed: int,
    *,
    one_qubit_error: float,
    two_qubit_error: float,
    readout_error: float,
) -> Run:
    """Simulate with a three-number noise model on fully connected qubits.

    * ``one_qubit_error``: chance that an ``sx`` or ``x`` gate scrambles its qubit
    * ``two_qubit_error``: chance that a ``cx`` gate scrambles its two qubits
    * ``readout_error``: chance that a measured 0 is reported as 1, or 1 as 0

    "Scrambles" is depolarizing noise: the qubits are replaced by random ones.
    """
    for name, value in (
        ("one_qubit_error", one_qubit_error),
        ("two_qubit_error", two_qubit_error),
        ("readout_error", readout_error),
    ):
        if not 0 <= value <= 1:
            raise ValueError(f"{name} must be between 0 and 1, got {value}")

    model = NoiseModel(basis_gates=CUSTOM_BASIS_GATES)
    model.add_all_qubit_quantum_error(depolarizing_error(one_qubit_error, 1), ["sx", "x"])
    model.add_all_qubit_quantum_error(depolarizing_error(two_qubit_error, 2), ["cx"])
    flip = [[1 - readout_error, readout_error], [readout_error, 1 - readout_error]]
    model.add_all_qubit_readout_error(ReadoutError(flip))
    simulator = AerSimulator(noise_model=model, basis_gates=CUSTOM_BASIS_GATES)
    return _transpile_and_run(circuit, simulator, "custom noise", shots, seed)


def fake_backend(name: str) -> Any:
    """Return the named fake backend from ``qiskit_ibm_runtime.fake_provider``."""
    backend_class = getattr(fake_provider, name, None)
    if not name.startswith("Fake") or not isinstance(backend_class, type):
        raise ValueError(f"unknown fake backend {name!r}; try 'FakeTorino' or 'FakeBrisbane'")
    return backend_class()


def transpile_for(qc: QuantumCircuit, backend: Any, seed: int) -> QuantumCircuit:
    """Rewrite ``qc`` using only the gates and qubit connections ``backend`` has."""
    manager = generate_preset_pass_manager(
        optimization_level=3, backend=backend, seed_transpiler=seed
    )
    return manager.run(qc)


def two_qubit_gate_count(qc: QuantumCircuit) -> int:
    """Count the gates that act on two or more qubits (barriers are not gates)."""
    return sum(
        1
        for instruction in qc.data
        if instruction.operation.num_qubits >= 2 and instruction.operation.name != "barrier"
    )


def _transpile_and_run(
    circuit: Circuit, simulator: AerSimulator, label: str, shots: int, seed: int
) -> Run:
    if shots < 1:
        raise ValueError(f"shots must be at least 1, got {shots}")
    executed = transpile_for(to_qiskit(circuit, measure=True), simulator, seed)
    counts = simulator.run(executed, shots=shots, seed_simulator=seed).result().get_counts()
    return Run(
        label=label,
        counts={str(bits): int(count) for bits, count in counts.items()},
        shots=shots,
        depth=executed.depth(),
        two_qubit_gates=two_qubit_gate_count(executed),
    )
