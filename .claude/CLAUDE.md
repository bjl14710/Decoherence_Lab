# Decoherence Lab — project rules

A learning project: a quantum circuit simulator written by hand in NumPy,
checked against Qiskit, compared with noise models, and run on real IBM
hardware. The owner is an embedded/verification engineer who is new to quantum
computing. **The point is to learn**, so explanations matter as much as code.

## Commands

```bash
uv sync --locked --all-extras     # install everything
uv run pytest -q                  # tests (about 25 s)
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run streamlit run app/main.py  # the GUI
uv run decoherence-lab run --circuit grover --qubits 3 --marked 101   # dry run
uv run python tools/run_hdl_tests.py   # VHDL tests; needs GHDL (see hdl/README.md)
uv run pytest -q --junitxml=build/test-results.xml && \
  uv run python tools/traceability.py build/test-results.xml build/hdl/results.xml   # rebuild the trace matrix (after the HDL tests)
```

All four checks must pass before a commit. CI runs the same four on Python
3.11 and 3.13.

## Where things are

| Path | What |
|---|---|
| `src/decoherence_lab/gates.py`, `statevector.py`, `circuit.py`, `grover.py`, `circuits.py` | The hand-written simulator. NumPy only. Must not import Qiskit. |
| `qiskit_bridge.py`, `noise.py`, `hardware.py` | The only modules that touch Qiskit, Aer and the IBM runtime. |
| `metrics.py`, `results.py`, `plots.py`, `cli.py` | Distances, saved-run files, charts, the `decoherence-lab` command. |
| `app/main.py` | Streamlit GUI. Calls `import_qiskit_safely()` first (see below). |
| `tests/fakes.py`, `tests/conftest.py` | Stubs for the IBM service. Tests never need a token. |
| `src/decoherence_lab/control/` | Phase 2: bit-exact models of the control electronics (NCO, pulses, readout demodulator) that the VHDL must match sample for sample, plus float plant models (`qubit.py`, the resonator half of `readout.py`). |
| `hdl/rtl/`, `hdl/tests/` | VHDL-2008 (`numeric_std` only, synchronous reset, generics, no vendor IP) and its cocotb testbenches, each comparing a block with its Python model. New blocks go in `BENCHES` in `tools/run_hdl_tests.py`. |
| `docs/control/requirements.md`, `tools/traceability.py` | Requirement IDs (`CTL-…`). Code says `Implements: <ID>` (VHDL in a comment), tests say `Verifies: <ID>`; regenerate `docs/control/traceability.md` after changing tests. |
| `tools/control_figures.py` | Regenerates the control-layer figures in `docs/control/figures/` and prints the numbers the learning notes quote. |
| `docs/videos/`, `.claude/skills/video-quantum/` | Finished narrated videos with their sources, and the props, scenes and storyboards they are made from. `tools/video_data.py` records the numbers they show. |
| `docs/learning/NN-*.md` | Plain-language notes, one per step. |
| `results/` | Saved real-hardware runs (JSON). |

## Rules that are easy to break

1. **Bit order is little-endian everywhere, as in Qiskit.** Qubit 0 is the
   rightmost character of a bitstring and the least significant bit. Qubit `q`
   is axis `n - 1 - q` of the reshaped state. Multi-qubit gate matrices are
   little-endian too (first listed qubit = least significant bit).
2. **Never invent a result.** Every number or plot in the README, docs or a PR
   comes from code that was run. Label it *simulated* or *real hardware*, with
   backend name, date and shot count. If a run does not exist, say so.
3. **Real hardware costs money and queue time.** `decoherence-lab run` is a
   dry run unless `--confirm` is given. Do not add `--confirm` against a real
   backend unless the human asked for that run. Simulate first.
4. **Secrets.** The IBM token comes only from `QISKIT_IBM_TOKEN` or the saved
   `qiskit-ibm-runtime` account. Never read, print or commit `.env`.
5. **CI never touches real hardware** and no test may need the network.
6. **Check APIs against the installed version**, not memory:
   `uv run python -c "import inspect, qiskit; ..."`. Versions are pinned in
   `pyproject.toml` and `uv.lock`.
7. **Qiskit + Python 3.13 thread bug.** Importing Qiskit first on a thread that
   later exits makes the next `QuantumCircuit()` on another thread crash.
   Streamlit runs each rerun on a new thread, so the app must call
   `decoherence_lab.qiskit_import.import_qiskit_safely()` before any module
   that imports Qiskit. Do not remove it.
8. **Seed anything random** (sampling, transpiling, noise) so results repeat.

## Writing for this project

- Plain language for a smart engineer with no physics background. Define each
  term the first time, use small worked examples with real numbers.
- Each change that adds a concept adds or extends a note in `docs/learning/`
  and a line in `docs/learning/README.md`.
- One small pull request per step, with what, why and how to test.

## Learning commands

`/teach`, `/drill-me`, `/feynman`, `/relearn`, `/speak`, `/terms`,
`/generate-questions`, `/zoom-out`, `/explain`, `/elaborate`, `/recap`,
`/teach-changes` and `/write-walkthrough` keep their state in `docs/learning/`
(`PROGRESS.md`, `GLOSSARY.md`, `lessons/`, `drills/`, `vocab/`, `interviews/`)
and `docs/walkthroughs/`. Read `PROGRESS.md` and `GLOSSARY.md` before teaching
and use the glossary's terms. After explaining something new, offer `/teach`
or `/drill-me` on it.

## Coaching (coach mode, `/coach 1-4`)

Every hand-off teaches two things, and both go in the "Your turn" message:

1. **Why this code.** What depends on it, what breaks or lies without it, and
   why it sits where it sits in this codebase.
2. **The information around the concept.** Before the task, in plain lines:
   what each named thing *is*, where the concept comes from, how it is used in
   the field, and the one confusion people usually have with it.

The code is the exercise; the surrounding information is the lesson. Keep the
whole message short enough to read while working (context ≤ 10 lines, then the
block). Run the engine from the repository root: `python3 .claude/tools/coach.py`.

## Keeping token use low

- Use the `explorer` subagent to map code you have not read, instead of
  reading whole files into the main conversation.
- Use `debugger` for noisy debugging and `context-compressor` or `/handoff`
  when a session has grown long.
- Run one test file (`uv run pytest -q tests/test_grover.py`) while iterating;
  run the full suite once before committing.
