# Decoherence Lab

[![CI](https://github.com/bjl14710/Decoherence_Lab/actions/workflows/ci.yml/badge.svg)](https://github.com/bjl14710/Decoherence_Lab/actions/workflows/ci.yml)

Decoherence Lab is a hands-on quantum computing test bench. Build circuits
like Grover's search, simulate them exactly on a laptop, then run the same
circuits on real IBM quantum hardware. It shows the math step by step and
compares ideal results against real-device noise, as groundwork for exploring
error correction.

It is built the way a hardware test bench is built: **simulate first, verify,
then spend scarce real-hardware time.** IBM's free plan gives only minutes of
quantum processor time per month, so nothing is sent to a real device until
the same circuit has been checked in simulation.

## Project status

**The simulator works.** A from-scratch, NumPy-only state-vector simulator
runs circuits of single- and two-qubit gates, records the state after every
gate, and samples measurements. It agrees with Qiskit's exact simulator on
random circuits. Grover's search is next.

```python
from decoherence_lab.circuit import Circuit
from decoherence_lab.statevector import sample

bell = Circuit(2).h(0).cx(0, 1)
sample(bell.final_state(), shots=1000, seed=1)
# {'00': 493, '11': 507}   (simulated)
```

## Roadmap

Each step is one small, reviewable pull request with tests and a plain-language
[learning note](docs/learning/README.md).

| # | Step | Status |
|---|------|--------|
| 1 | Scaffold: packaging, lint, type-check, tests, CI | ✅ done |
| 2 | From-scratch state-vector simulator (NumPy only) | ✅ done |
| 3 | Grover's search, 2–4 qubits, with a step-by-step amplitude trace | ⬜ planned |
| 4 | Plots and an interactive Streamlit app | ⬜ planned |
| 5 | Ideal vs. noisy comparison with Qiskit Aer noise models | ⬜ planned |
| 6 | Real IBM hardware runner: dry run by default, results saved as evidence | ⬜ planned |

### Later

- Error correction with [Stim](https://github.com/quantumlib/Stim): a
  repetition code and a small surface code, measuring how the logical error
  rate scales with code distance
- A simple decoder, then a comparison against PyMatching
- Notes on real-time decoding latency (FPGA decoders)

## Setup

Requires Python 3.11 or newer and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/bjl14710/Decoherence_Lab.git
cd Decoherence_Lab
uv sync --all-extras
```

This creates `.venv/` and installs the exact versions recorded in `uv.lock`.
The simulator itself needs only NumPy; `--all-extras` adds Qiskit, which the
tests use to cross-check it.

## Development

The same four checks run in CI on every pull request:

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
```

CI never touches real quantum hardware.

## Ground rules

- **No invented results.** Every number and plot in this repository comes
  from code that was actually run, and is labelled *simulated* or *real
  hardware* (with backend, date and shot count).
- **No secrets in git.** The IBM token is read from the environment or from
  the standard `qiskit-ibm-runtime` saved account. See
  [`.env.example`](.env.example).

## License

[MIT](LICENSE)
