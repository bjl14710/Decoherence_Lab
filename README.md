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

**You can step through Grover's search in a browser.** A from-scratch,
NumPy-only state-vector simulator runs circuits gate by gate and agrees with
Qiskit's exact simulator on random circuits. An interactive app shows the
amplitudes and probabilities after every step, then the measured counts.

![The app stepping through Grover's search on 3 qubits, stopped just after the oracle](docs/images/app-grover-oracle.png)

*Screenshot of the app running locally on 2026-12-20. All values are
**simulated**: 3-qubit Grover's search for `101`, shown just after the first
oracle. The marked item's amplitude is negative, yet every probability is
still 0.125. 1000 simulated shots (seed 1) return `101` 940 times.*

Noise models, and the comparison of ideal against noisy results, are next.

## Run the app

```bash
uv run streamlit run app/main.py
```

Pick a circuit in the sidebar (Bell state, GHZ state or Grover's search),
then drag the **Step** slider to watch the state change.

The same thing from Python:

```python
from decoherence_lab.grover import grover_circuit
from decoherence_lab.statevector import sample

circuit = grover_circuit(num_qubits=3, marked=0b101)
sample(circuit.final_state(), shots=1000, seed=1)
# {'000': 8, '001': 13, '010': 5, '011': 13, '100': 6, '101': 940, '110': 6, '111': 9}
# (simulated; theory says 94.5% for '101')
```

## Roadmap

Each step is one small, reviewable pull request with tests and a plain-language
[learning note](docs/learning/README.md).

| # | Step | Status |
|---|------|--------|
| 1 | Scaffold: packaging, lint, type-check, tests, CI | ✅ done |
| 2 | From-scratch state-vector simulator (NumPy only) | ✅ done |
| 3 | Grover's search, 2–4 qubits, with a step-by-step amplitude trace | ✅ done |
| 4 | Plots and an interactive Streamlit app | ✅ done |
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
The simulator itself needs only NumPy. `--all-extras` adds Qiskit (used to
cross-check it and draw circuits) and the app's dependencies.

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
