"""The hardware runner, exercised without IBM: local devices and a stub service."""

import pytest

from decoherence_lab import hardware, results
from decoherence_lab.circuits import CircuitSpec
from tests.fakes import StubService, device

GROVER = CircuitSpec.grover(3, 0b101)


def test_fake_names_load_local_snapshots_without_a_service() -> None:
    # conftest makes hardware.connect() fail, so success proves no connection was tried.
    assert hardware.get_backend("fake_manila", 2).name == "fake_manila"
    assert hardware.get_backend("FakeManilaV2", 2).name == "fake_manila"


def test_unknown_fake_backend_is_an_error() -> None:
    with pytest.raises(ValueError, match="unknown fake backend"):
        hardware.get_backend("fake_nowhere", 2)


def test_least_busy_asks_for_a_real_operational_device_that_is_big_enough() -> None:
    service = StubService()
    backend = hardware.get_backend("least_busy", 3, service)
    assert backend.name == "ibm_least_busy"
    assert service.calls == [
        ("least_busy", {"min_num_qubits": 3, "operational": True, "simulator": False})
    ]


def test_a_named_device_is_looked_up_by_name() -> None:
    service = StubService()
    assert hardware.get_backend("ibm_torino", 3, service).name == "ibm_torino"
    assert service.calls == [("backend", "ibm_torino")]


def test_a_real_device_without_a_service_tries_to_connect() -> None:
    with pytest.raises(AssertionError, match="tried to connect to IBM"):
        hardware.get_backend("ibm_torino", 3)


def test_plan_reports_the_transpiled_cost_and_submits_nothing() -> None:
    plan = hardware.plan_run(GROVER, device(), shots=2000, seed=1)
    assert plan.source == results.REAL_HARDWARE
    assert plan.backend_name == "ibm_test"
    assert plan.two_qubit_gates > 20
    assert plan.depth > plan.two_qubit_gates
    assert set(plan.transpiled.count_ops()) <= {"rz", "sx", "x", "cx", "measure", "barrier"}
    summary = plan.summary()
    assert "grover, 3 qubits, marked item 101, 2 round(s)" in summary
    assert "ibm_test (real hardware)" in summary
    assert f"Two-qubit gates:  {plan.two_qubit_gates}" in summary


def test_plan_labels_a_fake_backend_as_a_local_noise_model() -> None:
    plan = hardware.plan_run(CircuitSpec.bell(), hardware.get_backend("fake_manila", 2), 100, 1)
    assert plan.source == results.LOCAL_NOISE_MODEL


def test_plan_warns_when_the_circuit_is_too_long_to_survive() -> None:
    long = hardware.plan_run(CircuitSpec.grover(4, 0b1011), device(), 100, 1)
    short = hardware.plan_run(CircuitSpec.bell(), device(), 100, 1)
    assert long.two_qubit_gates > hardware.MANY_TWO_QUBIT_GATES
    assert "mostly noise" in long.summary()
    assert "Warning" not in short.summary()


@pytest.mark.parametrize("shots", [0, -5, hardware.MAX_SHOTS + 1])
def test_plan_refuses_shot_counts_outside_the_budget_guard(shots: int) -> None:
    with pytest.raises(ValueError, match="shots must be between 1 and 10000"):
        hardware.plan_run(CircuitSpec.bell(), device(), shots, 1)


def test_submit_then_collect_produces_a_complete_record() -> None:
    backend = device()
    plan = hardware.plan_run(GROVER, backend, shots=500, seed=1)

    pending, job = hardware.submit(plan, backend)
    assert pending.status == results.SUBMITTED
    assert pending.counts == {}
    assert pending.job_id == job.job_id()
    assert pending.versions.keys() == {"qiskit", "qiskit-ibm-runtime"}

    done = hardware.collect(pending, job)
    assert done.status == results.DONE
    assert sum(done.counts.values()) == done.shots == 500
    assert max(done.counts, key=done.counts.__getitem__) == "101"
    assert done.qpu_seconds is not None
    assert (done.backend, done.depth, done.two_qubit_gates) == (
        "ibm_test",
        plan.depth,
        plan.two_qubit_gates,
    )


def test_a_rehearsal_records_no_device_time() -> None:
    backend = hardware.get_backend("fake_manila", 2)
    plan = hardware.plan_run(CircuitSpec.bell(), backend, 100, 1)
    done = hardware.collect(*hardware.submit(plan, backend))
    assert not done.is_real
    assert done.qpu_seconds is None
