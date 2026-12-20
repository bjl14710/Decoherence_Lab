"""The command line: dry run by default, and nothing reaches IBM in tests."""

from pathlib import Path
from typing import Any

import pytest

from decoherence_lab import cli, hardware, results
from decoherence_lab.circuits import CircuitSpec
from tests.fakes import StubJob, StubService

GROVER_ARGS = ["run", "--circuit", "grover", "--qubits", "3", "--marked", "101"]


@pytest.fixture
def service(monkeypatch: pytest.MonkeyPatch) -> StubService:
    stub = StubService()
    monkeypatch.setattr(hardware, "connect", lambda: stub)
    return stub


@pytest.fixture(autouse=True)
def in_tmp_dir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Run every command in an empty directory so the default results/ is isolated."""
    monkeypatch.chdir(tmp_path)


def test_without_confirm_it_prints_the_plan_and_submits_nothing(
    service: StubService, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def must_not_submit(*args: Any) -> None:
        raise AssertionError("a dry run submitted a job")

    monkeypatch.setattr(hardware, "submit", must_not_submit)
    code = cli.main([*GROVER_ARGS, "--backend", "ibm_torino", "--shots", "2000"])
    output = capsys.readouterr().out
    assert code == 0
    assert "Backend:          ibm_torino (real hardware)" in output
    assert "Shots:            2000" in output
    assert "Transpiled depth:" in output
    assert "Two-qubit gates:" in output
    assert "DRY RUN: nothing was submitted. Add --confirm to run on ibm_torino." in output
    assert not Path("results").exists()


def test_confirm_on_a_real_device_saves_the_result_as_evidence(
    service: StubService, capsys: pytest.CaptureFixture[str]
) -> None:
    code = cli.main([*GROVER_ARGS, "--backend", "least_busy", "--shots", "500", "--confirm"])
    output = capsys.readouterr().out
    assert code == 0
    assert service.calls[0][0] == "least_busy"
    [saved] = results.load_all(Path("results"))
    assert saved.is_real
    assert saved.status == results.DONE
    assert saved.backend == "ibm_least_busy"
    assert saved.circuit == CircuitSpec.grover(3, 0b101)
    assert sum(saved.counts.values()) == 500
    assert f"Submitted job {saved.job_id} to ibm_least_busy." in output
    assert "Marked item 101 measured in" in output
    assert "Device time used:" in output


def test_a_local_rehearsal_is_not_saved_unless_a_directory_is_given(
    capsys: pytest.CaptureFixture[str],
) -> None:
    args = ["run", "--circuit", "bell", "--backend", "fake_manila", "--shots", "200", "--confirm"]
    assert cli.main(args) == 0
    assert "Not saved: this was a local rehearsal." in capsys.readouterr().out
    assert not Path("results").exists()

    assert cli.main([*args, "--output-dir", "rehearsals"]) == 0
    [saved] = results.load_all(Path("rehearsals"))
    assert saved.source == results.LOCAL_NOISE_MODEL


def test_collect_finishes_a_run_whose_wait_was_interrupted(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    backend = hardware.get_backend("ibm_torino", 2, StubService())
    pending, _ = hardware.submit(hardware.plan_run(CircuitSpec.bell(), backend, 100, 1), backend)
    results.save(pending, Path("results"))
    stub = StubService({pending.job_id: StubJob({"00": 48, "11": 52})})
    monkeypatch.setattr(hardware, "connect", lambda: stub)

    assert cli.main(["collect"]) == 0
    [saved] = results.load_all(Path("results"))
    assert saved.status == results.DONE
    assert saved.counts == {"00": 48, "11": 52}
    assert saved.qpu_seconds == 3.0
    assert "Device time used: 3 s" in capsys.readouterr().out


def test_collect_leaves_a_still_queued_job_alone(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    backend = hardware.get_backend("ibm_torino", 2, StubService())
    pending, _ = hardware.submit(hardware.plan_run(CircuitSpec.bell(), backend, 100, 1), backend)
    results.save(pending, Path("results"))
    stub = StubService({pending.job_id: StubJob({}, finished=False)})
    monkeypatch.setattr(hardware, "connect", lambda: stub)

    assert cli.main(["collect"]) == 0
    assert "still QUEUED" in capsys.readouterr().out
    assert results.load_all(Path("results"))[0].status == results.SUBMITTED


def test_collect_with_nothing_pending_does_not_connect(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["collect"]) == 0
    assert "No unfinished runs" in capsys.readouterr().out


@pytest.mark.parametrize("marked", ["10", "1x1", "1011"])
def test_a_bad_marked_item_is_a_usage_error(
    marked: str, capsys: pytest.CaptureFixture[str]
) -> None:
    code = cli.main(
        [
            "run",
            "--circuit",
            "grover",
            "--qubits",
            "3",
            "--marked",
            marked,
            "--backend",
            "fake_manila",
        ]
    )
    assert code == 2
    assert "--marked must be 3 characters of 0 and 1" in capsys.readouterr().err


def test_too_many_shots_is_refused_before_anything_is_sent(
    service: StubService, capsys: pytest.CaptureFixture[str]
) -> None:
    code = cli.main([*GROVER_ARGS, "--backend", "ibm_torino", "--shots", "999999", "--confirm"])
    assert code == 2
    assert "shots must be between 1 and 10000" in capsys.readouterr().err
    assert not Path("results").exists()


def test_a_missing_account_gives_instructions_not_a_traceback(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from qiskit_ibm_runtime.accounts.exceptions import AccountNotFoundError

    def no_account() -> None:
        raise AccountNotFoundError("Unable to find account.")

    monkeypatch.setattr(hardware, "connect", no_account)
    code = cli.main([*GROVER_ARGS, "--backend", "ibm_torino"])
    assert code == 1
    assert ".env.example" in capsys.readouterr().err


def test_env_file_values_are_loaded_but_never_override_the_environment(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    env = tmp_path / ".env"
    env.write_text("# a comment\nQISKIT_IBM_TOKEN='from-file'\nEMPTY=\nOTHER=kept\n\n")
    monkeypatch.setenv("OTHER", "from-environment")
    cli.load_env_file(env)
    import os

    assert os.environ["QISKIT_IBM_TOKEN"] == "from-file"
    assert os.environ["OTHER"] == "from-environment"
    assert "EMPTY" not in os.environ
    monkeypatch.delenv("QISKIT_IBM_TOKEN")
    cli.load_env_file(tmp_path / "missing.env")  # a missing file is fine
