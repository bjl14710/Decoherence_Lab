# Demo and proof

What the repository does, shown by running it. Everything on this page was
produced on **2026-12-20** on one machine (Python 3.13.18, Qiskit 2.6.3,
qiskit-aer 0.18.4, NumPy 2.5.5, Streamlit 1.68.0).

**Everything here is simulated.** No circuit has been run on real hardware
yet, and nothing on this page claims otherwise. The last screenshot shows what
the app displays in that case.

## Video (1 min 46 s)

[**decoherence-lab-demo.mp4**](decoherence-lab-demo.mp4) (1.7 MB, 1280×720, no
sound). Open the file on GitHub to play it, or download it.

It is a recording of the real app (`uv run streamlit run app/main.py`) driven
by a script, [`record.js`](record.js). The script moves the controls and adds
the dark caption bar; every chart and number is drawn by the app.

| Time (about) | What happens |
|---|---|
| 0:00 | Bell state, one gate at a time: `00` → H → CNOT → entangled |
| 0:20 | Grover's search on 3 qubits (marked item `101`), one stage at a time |
| 0:57 | 1000 simulated measurements of the final state |
| 1:04 | Why 2 rounds: with 3 rounds the chance of success falls to 33% |
| 1:17 | The same circuit with a noise model of a real IBM device |
| 1:29 | 4 qubits: 161 two-qubit gates, about half the shots succeed |
| 1:40 | Section 6, real hardware: empty, because no run exists |

The Grover part as a GIF (33 s):

![Stepping through Grover's search: superposition, oracle, diffuser, twice](grover-steps.gif)

## Screenshots

Frames saved by the same script during the recording. Sidebar settings are
visible in each: 1000 shots, seed 1.

| Screenshot | What to look at |
|---|---|
| [Oracle](screens/grover-oracle.png) | The marked item's amplitude is −0.354; every probability is still 0.125 |
| [After two rounds](screens/grover-final.png) | Probability of `101` is 0.945 |
| [Measurement](screens/measure.png) | 940 of 1000 simulated shots give `101` (94.0%; exact value 94.5%) |
| [Rounds](screens/rounds.png) | 3 rounds instead of 2: chance of success 0.330 |
| [Noise, 3 qubits](screens/noise-3-qubits.png) | `fake_torino` noise model: 37 two-qubit gates, `101` in 81.7% of shots |
| [Noise, 4 qubits](screens/noise-4-qubits.png) | 161 two-qubit gates, marked item in 51.6% of shots |
| [Real hardware](screens/real-hardware-empty.png) | "No real-hardware run ... has been saved", and the command to make one |

## The math, checked three ways

[`check_math.py`](check_math.py) computes the chance that Grover's search
finds the marked item in three independent ways: the textbook formula
sin²((2k+1)·θ), this project's own simulator, and Qiskit's exact simulator.

```bash
uv run python docs/demo/check_math.py
```

```text
qubits  rounds  formula    this simulator  Qiskit
     2       1  1.0000000  1.0000000       1.0000000
     3       2  0.9453125  0.9453125       0.9453125
     4       3  0.9613190  0.9613190       0.9613190
     5       4  0.9991823  0.9991823       0.9991823
```

(Exact calculation, no sampling, so there is no shot count.)

## Tests

```bash
uv run pytest -q
```

```text
........................................................................ [ 56%]
........................................................................ [ 85%]
......................................                                   [100%]
254 passed in 27.29s
```

`uv run ruff check .`, `uv run ruff format --check .` and `uv run mypy` also
pass. The same four checks run in GitHub Actions on Python 3.11 and 3.13 for
every pull request; no test contacts IBM or needs a token.

## The hardware runner, rehearsed locally

The command that will submit to a real device, pointed at a **local noise
model** instead (`fake_torino`, 2000 shots). Without `--confirm` it only
plans:

```bash
uv run decoherence-lab run --circuit grover --qubits 3 --marked 101 --backend fake_torino --shots 2000
```

```text
Circuit:          grover, 3 qubits, marked item 101, 2 round(s)
Backend:          fake_torino (local noise model)
Shots:            2000
Transpiled depth: 134
Two-qubit gates:  37

DRY RUN: nothing was submitted. Add --confirm to run on fake_torino.
```

With `--confirm` added:

```text
Circuit:          grover, 3 qubits, marked item 101, 2 round(s)
Backend:          fake_torino (local noise model)
Shots:            2000
Transpiled depth: 134
Two-qubit gates:  37

Submitted job 4e4291be-6304-4a7d-a1ef-2c6823e99d5b to fake_torino.

Result from fake_torino (local noise model), 2000 shots:
  101  1607
  111  80
  100  69
  001  64
  110  54
  011  46
  000  42
  010  38
Marked item 101 measured in 80.3% of shots.
Not saved: this was a local rehearsal. Use --output-dir to keep it.
```

The sampling in this rehearsal is not seeded, so the counts change by a few
tens from run to run.

## What is not shown

A result from a real quantum computer. That needs an IBM Quantum account and
a token, which were deliberately not available where this was produced. The
steps are in [note 05](../learning/05-running-on-real-hardware.md).
