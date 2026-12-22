"""Run a circuit on real IBM quantum hardware, in two deliberate steps.

1. :func:`plan_run` transpiles the circuit for a device and reports what
   would be executed. It costs nothing.
2. :func:`submit` sends the job, and :func:`collect` fetches its result.
   Only these spend device time.

A backend named ``fake_...`` is a local noise-model rehearsal of the same
code path: same transpiler, same sampler interface, no account, no cost.

Needs the ``qiskit`` extra. Credentials come from the ``QISKIT_IBM_TOKEN``
environment variable or the account saved by ``qiskit-ibm-runtime``; this
module never reads or stores a token itself.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import qiskit
import qiskit_ibm_runtime
from qiskit import QuantumCircuit
from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2, fake_provider

from decoherence_lab import noise
from decoherence_lab.circuits import CircuitSpec
from decoherence_lab.qiskit_bridge import to_qiskit
from decoherence_lab.results import LOCAL_NOISE_MODEL, REAL_HARDWARE, SUBMITTED, RunRecord

# One job's shots are capped so a typo cannot burn the monthly allowance.
MAX_SHOTS = 10_000
# Past this many two-qubit gates, expect the result to be mostly noise.
MANY_TWO_QUBIT_GATES = 100
LEAST_BUSY = "least_busy"


@dataclass(frozen=True)
class Plan:
    """What would be executed: the transpiled circuit and its cost."""

    spec: CircuitSpec
    backend_name: str
    source: str
    shots: int
    seed: int
    depth: int
    two_qubit_gates: int
    transpiled: QuantumCircuit

    def summary(self) -> str:
        lines = [
            f"Circuit:          {self.spec.describe()}",
            f"Backend:          {self.backend_name} ({self.source})",
            f"Shots:            {self.shots}",
            f"Transpiled depth: {self.depth}",
            f"Two-qubit gates:  {self.two_qubit_gates}",
        ]
        if self.two_qubit_gates > MANY_TWO_QUBIT_GATES:
            lines.append(
                f"Warning: more than {MANY_TWO_QUBIT_GATES} two-qubit gates. "
                "Expect the result to be mostly noise."
            )
        return "\n".join(lines)


def is_rehearsal(backend_name: str) -> bool:
    return backend_name.lower().startswith("fake")


def connect() -> QiskitRuntimeService:
    """Open the IBM account from the environment or the saved account file."""
    return QiskitRuntimeService()


def get_backend(backend_name: str, num_qubits: int, service: Any = None) -> Any:
    """Return the named backend. ``service`` is only used for real devices.

    ``fake_torino`` (or ``FakeTorino``) loads a local snapshot. ``least_busy``
    asks IBM for the real device with the shortest queue.
    """
    if is_rehearsal(backend_name):
        # Accept the class name (FakeManilaV2) or the device name (fake_manila);
        # older snapshots have a V2 suffix on the class only.
        camel = "".join(part.capitalize() for part in backend_name.split("_"))
        for class_name in (backend_name, camel, camel + "V2"):
            if hasattr(fake_provider, class_name):
                return noise.fake_backend(class_name)
        raise ValueError(f"unknown fake backend {backend_name!r}; try 'fake_torino'")
    if service is None:
        service = connect()
    if backend_name == LEAST_BUSY:
        return service.least_busy(min_num_qubits=num_qubits, operational=True, simulator=False)
    return service.backend(backend_name)


def plan_run(spec: CircuitSpec, backend: Any, shots: int, seed: int) -> Plan:
    """Transpile the circuit for ``backend`` and describe the job. Submits nothing."""
    if not 1 <= shots <= MAX_SHOTS:
        raise ValueError(f"shots must be between 1 and {MAX_SHOTS}, got {shots}")
    transpiled = noise.transpile_for(to_qiskit(spec.build(), measure=True), backend, seed)
    return Plan(
        spec=spec,
        backend_name=backend.name,
        source=LOCAL_NOISE_MODEL if is_rehearsal(backend.name) else REAL_HARDWARE,
        shots=shots,
        seed=seed,
        depth=transpiled.depth(),
        two_qubit_gates=noise.two_qubit_gate_count(transpiled),
        transpiled=transpiled,
    )


def submit(plan: Plan, backend: Any) -> tuple[RunRecord, Any]:
    """Send the job. Returns a record with no counts yet, and the running job."""
    job = SamplerV2(mode=backend).run([plan.transpiled], shots=plan.shots)
    record = RunRecord(
        source=plan.source,
        status=SUBMITTED,
        backend=plan.backend_name,
        date=datetime.now(UTC).isoformat(timespec="seconds"),
        job_id=job.job_id(),
        shots=plan.shots,
        circuit=plan.spec,
        depth=plan.depth,
        two_qubit_gates=plan.two_qubit_gates,
        seed_transpiler=plan.seed,
        versions={
            "qiskit": qiskit.__version__,
            "qiskit-ibm-runtime": qiskit_ibm_runtime.__version__,
        },
        counts={},
    )
    return record, job


def collect(record: RunRecord, job: Any) -> RunRecord:
    """Wait for ``job`` to finish and return the record completed with its counts."""
    # measure_all() names its classical register "meas".
    counts = job.result()[0].data.meas.get_counts()
    qpu_seconds = float(job.usage()) if record.is_real else None
    return record.finished({str(bits): int(n) for bits, n in counts.items()}, qpu_seconds)
