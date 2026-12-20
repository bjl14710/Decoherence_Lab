"""Command line: ``decoherence-lab run`` and ``decoherence-lab collect``.

``run`` is a dry run unless ``--confirm`` is given. Nothing is ever submitted
to a device without it.
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from qiskit_ibm_runtime.exceptions import IBMAccountError

from decoherence_lab import hardware, results
from decoherence_lab.circuits import CircuitSpec
from decoherence_lab.metrics import success_probability

DEFAULT_RESULTS_DIR = Path("results")


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    load_env_file(Path(".env"))
    try:
        return int(args.handler(args))
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    except IBMAccountError as error:
        print(f"error: no usable IBM Quantum account. {error}", file=sys.stderr)
        print(
            "Put your token in .env (see .env.example), or rehearse locally with "
            "--backend fake_torino.",
            file=sys.stderr,
        )
        return 1


def run(args: argparse.Namespace) -> int:
    spec = _spec(args)
    backend = hardware.get_backend(args.backend, spec.num_qubits)
    plan = hardware.plan_run(spec, backend, args.shots, args.seed)
    print(plan.summary())

    if not args.confirm:
        print(f"\nDRY RUN: nothing was submitted. Add --confirm to run on {plan.backend_name}.")
        return 0

    record, job = hardware.submit(plan, backend)
    # Rehearsals are only saved when a directory is named, so that results/
    # holds nothing but real-hardware evidence.
    directory = args.output_dir or (DEFAULT_RESULTS_DIR if record.is_real else None)
    print(f"\nSubmitted job {record.job_id} to {record.backend}.")
    if directory and record.is_real:
        print(f"Saved the job ID to {results.save(record, directory)}.")
        print("Waiting for the result. If you stop waiting, the job still runs;")
        print("fetch it later with: decoherence-lab collect")

    record = hardware.collect(record, job)
    _print_outcome(record)
    if directory:
        print(f"Saved to {results.save(record, directory)}")
    else:
        print("Not saved: this was a local rehearsal. Use --output-dir to keep it.")
    return 0


def collect(args: argparse.Namespace) -> int:
    """Finish every saved record whose job was submitted but never collected."""
    pending = [r for r in results.load_all(args.output_dir) if r.status == results.SUBMITTED]
    if not pending:
        print(f"No unfinished runs in {args.output_dir}/.")
        return 0
    service = hardware.connect()
    for record in pending:
        job = service.job(record.job_id)
        if not job.in_final_state():
            print(f"{record.job_id} on {record.backend}: still {job.status()}, try again later.")
            continue
        done = hardware.collect(record, job)
        _print_outcome(done)
        print(f"Saved to {results.save(done, args.output_dir)}")
    return 0


def load_env_file(path: Path) -> None:
    """Copy ``KEY=value`` lines from a .env file into the environment.

    Variables that are already set win, and a missing file is fine. This is
    how the IBM token in ``.env`` reaches ``qiskit-ibm-runtime``.
    """
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        key, separator, value = line.strip().partition("=")
        if separator and key and not key.startswith("#") and value:
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def _print_outcome(record: results.RunRecord) -> None:
    print(f"\nResult from {record.backend} ({record.source}), {record.shots} shots:")
    for bits, count in sorted(record.counts.items(), key=lambda item: -item[1])[:8]:
        print(f"  {bits}  {count}")
    if record.circuit.marked is not None:
        found = success_probability(record.counts, record.circuit.marked)
        print(f"Marked item {record.circuit.marked} measured in {found:.1%} of shots.")
    if record.qpu_seconds is not None:
        print(f"Device time used: {record.qpu_seconds:.0f} s")


def _spec(args: argparse.Namespace) -> CircuitSpec:
    if args.circuit == "bell":
        return CircuitSpec.bell()
    if args.circuit == "ghz":
        return CircuitSpec.ghz(args.qubits)
    marked = args.marked or "1" * args.qubits
    if len(marked) != args.qubits or set(marked) - {"0", "1"}:
        raise ValueError(f"--marked must be {args.qubits} characters of 0 and 1, got {marked!r}")
    return CircuitSpec.grover(args.qubits, int(marked, 2), args.rounds)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="decoherence-lab", description="Run circuits on IBM quantum hardware, carefully."
    )
    commands = parser.add_subparsers(required=True)

    run_parser = commands.add_parser(
        "run", help="plan a run (dry run by default); submit it with --confirm"
    )
    run_parser.add_argument("--circuit", choices=["bell", "ghz", "grover"], required=True)
    run_parser.add_argument("--qubits", type=int, default=3, help="for ghz and grover (default 3)")
    run_parser.add_argument(
        "--marked", help="grover: the bitstring to search for (default: all 1s)"
    )
    run_parser.add_argument("--rounds", type=int, help="grover: rounds (default: the best number)")
    run_parser.add_argument(
        "--backend",
        required=True,
        help="a device name such as ibm_torino, 'least_busy', or a local rehearsal "
        "such as fake_torino",
    )
    run_parser.add_argument("--shots", type=int, default=1000)
    run_parser.add_argument("--seed", type=int, default=1, help="transpiler seed (default 1)")
    run_parser.add_argument(
        "--confirm", action="store_true", help="actually submit; without it nothing is sent"
    )
    run_parser.add_argument(
        "--output-dir",
        type=Path,
        help="where to save the result (default: results/, real runs only)",
    )
    run_parser.set_defaults(handler=run)

    collect_parser = commands.add_parser(
        "collect", help="fetch results of jobs that were submitted but not waited for"
    )
    collect_parser.add_argument("--output-dir", type=Path, default=DEFAULT_RESULTS_DIR)
    collect_parser.set_defaults(handler=collect)
    return parser


if __name__ == "__main__":
    sys.exit(main())
