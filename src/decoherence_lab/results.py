"""Saved records of runs on a device, one JSON file per run.

A record is written as soon as a job is submitted (``status`` "submitted",
no counts yet) and rewritten when the result arrives (``status`` "done"), so
a job's ID is never lost if the wait is interrupted.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from decoherence_lab.circuits import CircuitSpec

SCHEMA_VERSION = 1
REAL_HARDWARE = "real hardware"
LOCAL_NOISE_MODEL = "local noise model"
SUBMITTED, DONE = "submitted", "done"


@dataclass(frozen=True)
class RunRecord:
    """Everything needed to trust, and to reproduce, one run."""

    source: str  # REAL_HARDWARE or LOCAL_NOISE_MODEL
    status: str  # SUBMITTED or DONE
    backend: str
    date: str  # when the job was submitted, ISO 8601, UTC
    job_id: str
    shots: int
    circuit: CircuitSpec
    depth: int  # of the transpiled circuit
    two_qubit_gates: int  # in the transpiled circuit
    seed_transpiler: int
    versions: dict[str, str]
    counts: dict[str, int]
    qpu_seconds: float | None = None  # device time IBM billed for the job, if known

    @property
    def is_real(self) -> bool:
        return self.source == REAL_HARDWARE

    def file_name(self) -> str:
        stamp = self.date.replace(":", "").replace("-", "").split(".")[0].split("+")[0]
        return f"{stamp}_{self.backend}_{self.circuit.slug()}_{self.job_id}.json"

    def finished(self, counts: dict[str, int], qpu_seconds: float | None) -> RunRecord:
        return replace(self, status=DONE, counts=counts, qpu_seconds=qpu_seconds)


def save(record: RunRecord, directory: Path) -> Path:
    """Write ``record`` into ``directory`` and return the file's path."""
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / record.file_name()
    payload = {"schema_version": SCHEMA_VERSION, **asdict(record)}
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def load(path: Path) -> RunRecord:
    payload = json.loads(path.read_text(encoding="utf-8"))
    version = payload.pop("schema_version", None)
    if version != SCHEMA_VERSION:
        raise ValueError(f"{path}: unsupported schema_version {version!r}")
    payload["circuit"] = CircuitSpec(**payload["circuit"])
    return RunRecord(**payload)


def load_all(directory: Path) -> list[RunRecord]:
    """Return every record in ``directory``, oldest first. A missing directory is empty."""
    if not directory.is_dir():
        return []
    return sorted((load(path) for path in directory.glob("*.json")), key=lambda r: r.date)
