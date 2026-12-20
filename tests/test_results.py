"""Saved run records: what goes into a file must come back out unchanged."""

import json
from pathlib import Path

import pytest

from decoherence_lab import results
from decoherence_lab.circuits import CircuitSpec


def record(**changes: object) -> results.RunRecord:
    fields: dict[str, object] = {
        "source": results.REAL_HARDWARE,
        "status": results.DONE,
        "backend": "ibm_test",
        "date": "2026-12-20T09:30:45+00:00",
        "job_id": "job123",
        "shots": 1000,
        "circuit": CircuitSpec.grover(3, 0b101),
        "depth": 134,
        "two_qubit_gates": 37,
        "seed_transpiler": 1,
        "versions": {"qiskit": "2.6.3"},
        "counts": {"101": 800, "000": 200},
        "qpu_seconds": 3.0,
    }
    return results.RunRecord(**{**fields, **changes})  # type: ignore[arg-type]


def test_a_record_survives_a_round_trip_through_json(tmp_path: Path) -> None:
    original = record()
    path = results.save(original, tmp_path)
    assert results.load(path) == original


def test_file_name_carries_date_backend_circuit_and_job(tmp_path: Path) -> None:
    path = results.save(record(), tmp_path)
    assert path.name == "20261220T093045_ibm_test_grover-3q-101-r2_job123.json"


def test_saved_file_is_readable_json_with_a_schema_version(tmp_path: Path) -> None:
    payload = json.loads(results.save(record(), tmp_path).read_text())
    assert payload["schema_version"] == 1
    assert payload["circuit"] == {"name": "grover", "num_qubits": 3, "marked": "101", "rounds": 2}
    assert payload["counts"] == {"000": 200, "101": 800}


def test_finishing_a_submitted_record_overwrites_the_same_file(tmp_path: Path) -> None:
    pending = record(status=results.SUBMITTED, counts={}, qpu_seconds=None)
    first = results.save(pending, tmp_path)
    second = results.save(pending.finished({"101": 1000}, 2.5), tmp_path)
    assert first == second
    [loaded] = results.load_all(tmp_path)
    assert loaded.status == results.DONE
    assert loaded.counts == {"101": 1000}
    assert loaded.qpu_seconds == 2.5


def test_load_all_returns_oldest_first_and_tolerates_a_missing_directory(tmp_path: Path) -> None:
    results.save(record(date="2026-12-21T00:00:00+00:00", job_id="b"), tmp_path)
    results.save(record(date="2026-12-20T00:00:00+00:00", job_id="a"), tmp_path)
    assert [r.job_id for r in results.load_all(tmp_path)] == ["a", "b"]
    assert results.load_all(tmp_path / "nowhere") == []


def test_an_unknown_schema_version_is_rejected(tmp_path: Path) -> None:
    path = results.save(record(), tmp_path)
    path.write_text(path.read_text().replace('"schema_version": 1', '"schema_version": 99'))
    with pytest.raises(ValueError, match="unsupported schema_version 99"):
        results.load(path)


def test_only_real_hardware_records_count_as_real() -> None:
    assert record().is_real
    assert not record(source=results.LOCAL_NOISE_MODEL).is_real
