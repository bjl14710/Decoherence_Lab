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

**The whole bench works in simulation, and the hardware runner is ready.
No real-hardware run has been recorded yet.**

A from-scratch, NumPy-only state-vector simulator runs circuits gate by gate
and agrees with Qiskit's exact simulator on random circuits. An interactive
app shows the amplitudes and probabilities after every step, then the
measured counts.

![The app stepping through Grover's search on 3 qubits, stopped just after the oracle](docs/images/app-grover-oracle.png)

*Screenshot of the app running locally on 2026-12-20. All values are
**simulated**: 3-qubit Grover's search for `101`, shown just after the first
oracle. The marked item's amplitude is negative, yet every probability is
still 0.125. 1000 simulated shots (seed 1) return `101` 940 times.*

![Stepping through Grover's search in the app](docs/demo/grover-steps.gif)

*The app stepping through Grover's search (recorded 2026-12-20, **simulated**).
A [1 min 46 s video](docs/demo/decoherence-lab-demo.mp4) and the rest of the
evidence (test output, a three-way check of the math, a rehearsal of the
hardware runner) are on the [demo and proof page](docs/demo/README.md).*

### Ideal against noisy

The same circuits are also run through noise models built from real IBM
devices' recorded error rates. Chance of measuring the marked item in
Grover's search (**simulated**, Qiskit Aer, 4000 shots, seed 1):

| Qubits | Exact | Ideal, sampled | `fake_torino` noise model | `fake_brisbane` noise model | Two-qubit gates on `fake_torino` |
|---|---|---|---|---|---|
| 2 | 1.000 | 1.000 | 0.974 | 0.957 | 2 |
| 3 | 0.945 | 0.944 | 0.804 | 0.742 | 37 |
| 4 | 0.961 | 0.958 | 0.518 | 0.415 | 161 |

The circuit a device actually runs is far longer than the one you wrote, and
every extra two-qubit gate adds error.
[Note 4](docs/learning/04-noise-and-decoherence.md) explains why.

![Section 5 of the app: the same circuit with no noise, a device noise model, and a custom noise model](docs/images/app-noise-comparison.png)

*Screenshot of the app running locally on 2026-12-20. All values are
**simulated** (1000 shots, seed 1).*

### Real hardware

A command-line runner sends the same circuits to real IBM devices. It is a
dry run unless you add `--confirm`, and every real run is saved to
[`results/`](results/README.md) as evidence.

**That directory is empty.** Running on a device needs the repository
owner's IBM account and a few seconds of a small monthly allowance, and it
has not been done yet. Until a result file is committed there, nothing in
this repository comes from a real device.

## Run the app

```bash
uv run streamlit run app/main.py
```

Pick a circuit in the sidebar (Bell state, GHZ state or Grover's search),
then drag the **Step** slider to watch the state change. Section 5 compares
the ideal result against noise models.

The same thing from Python:

```python
from decoherence_lab.grover import grover_circuit
from decoherence_lab.statevector import sample

circuit = grover_circuit(num_qubits=3, marked=0b101)
sample(circuit.final_state(), shots=1000, seed=1)
# {'000': 8, '001': 13, '010': 5, '011': 13, '100': 6, '101': 940, '110': 6, '111': 9}
# (simulated; theory says 94.5% for '101')
```

## Run on real hardware

Simulate first, rehearse, and only then spend device time.

```bash
uv run decoherence-lab run --circuit grover --qubits 3 --marked 101 --backend fake_torino --shots 2000 --confirm
```

That is a **rehearsal** against a local noise model: the real code path, with
no account and no cost.

For a real device, copy `.env.example` to `.env`, add your IBM Quantum token,
and plan the run:

```bash
uv run decoherence-lab run --circuit grover --qubits 3 --marked 101 --backend least_busy --shots 1000
```

This submits nothing. It prints the target device, shot count, transpiled
depth and two-qubit gate count. To actually run it, repeat the command with
`--confirm`. The result is saved to `results/` and appears in section 6 of
the app. [Note 5](docs/learning/05-running-on-real-hardware.md) walks
through the whole routine.

## Roadmap

The project grows in phases; the full plan is in [docs/ROADMAP.md](docs/ROADMAP.md).
Phase 2, now in progress, adds a **simulated qubit-control layer**: the FPGA
signal chain that makes qubit pulses and reads qubits out. So far it has
bit-exact Python models of the oscillator (NCO), pulse generator and readout
demodulator, plus a simulated qubit and readout resonator to drive and read.
The first VHDL block, the NCO's phase accumulator, is in [hdl/](hdl/README.md)
and matches its model on every clock cycle in simulation; the rest of the VHDL
comes next. Nothing has been run on an FPGA. Every
requirement is traced to the code and tests that cover it
([requirements](docs/control/requirements.md),
[traceability matrix](docs/control/traceability.md)).

Phase 1 steps, each one small, reviewable pull request with tests and a
plain-language [learning note](docs/learning/README.md):

| # | Step | Status |
|---|------|--------|
| 1 | Scaffold: packaging, lint, type-check, tests, CI | ✅ done |
| 2 | From-scratch state-vector simulator (NumPy only) | ✅ done |
| 3 | Grover's search, 2–4 qubits, with a step-by-step amplitude trace | ✅ done |
| 4 | Plots and an interactive Streamlit app | ✅ done |
| 5 | Ideal vs. noisy comparison with Qiskit Aer noise models | ✅ done |
| 6 | Real IBM hardware runner: dry run by default, results saved as evidence | ✅ done (no real run recorded yet) |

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
The simulator itself needs only NumPy. `--all-extras` adds Qiskit (to
cross-check it, draw circuits and model noise) and the app's dependencies.

## Development

The same four checks run in CI on every pull request:

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
```


## Ground rules

- **No invented results.** Every number and plot in this repository comes
  from code that was actually run, and is labelled *simulated* or *real
  hardware* (with backend, date and shot count).
- **No secrets in git.** The IBM token is read from the environment or from
  the standard `qiskit-ibm-runtime` saved account. See
  [`.env.example`](.env.example).
- **CI never touches real hardware.** The tests replace the IBM connection
  with a stub, and fail if anything tries to connect for real.

## License

[MIT](LICENSE)
