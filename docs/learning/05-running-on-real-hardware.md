# 5. Running on real hardware

*Added with the hardware runner. Code:
[`hardware.py`](../../src/decoherence_lab/hardware.py),
[`cli.py`](../../src/decoherence_lab/cli.py),
[`results.py`](../../src/decoherence_lab/results.py). Assumes notes 1 to 4.*

**No real-hardware result exists in this repository yet.** This note explains
what happens when you run one and how to do it. The only output shown is
from a local rehearsal, and it is labelled as such.

## What changes when the device is real

On a simulator you call a function and get counts back. A real device is a
shared lab instrument on the other side of the internet:

| Step | What happens | Who waits |
|---|---|---|
| 1. Transpile | Your circuit is rewritten for one specific device (note 4). Done on your laptop. | nobody |
| 2. Submit | The circuit and a shot count are sent as a **job**. You get a job ID back at once. | nobody |
| 3. Queue | The job waits behind other people's. Minutes to hours on the free plan. | you |
| 4. Execute | The device runs the circuit `shots` times. Usually seconds. | the device |
| 5. Result | Counts come back, one bitstring per shot. | nobody |

Only step 4 uses up your allowance. IBM's free Open Plan gives about 10
minutes of device time per 28 days (check your dashboard for the current
figure). A job like ours uses a few seconds of it, so the allowance is
dozens of runs, not thousands. That is why every run here is planned first.

### Job, sampler, backend

Three words from the Qiskit API that the code uses:

- **Backend**: one device, such as `ibm_torino`. It knows its own native
  gates, wiring and current error rates.
- **Sampler**: the interface that takes circuits and returns counts. The
  installed version is `SamplerV2`. (Older tutorials use `execute()` or
  `backend.run()`, which no longer exist.)
- **Job**: one submission. Its ID lets you fetch the result later, even from
  another computer.

## The test-bench routine

The same order you would use with any scarce instrument.

### 1. Simulate exactly

Sections 1 to 4 of the app. Know the right answer before anything else.

### 2. Rehearse against a noise model

`fake_torino` is a local snapshot of a real device (note 4). The command is
the same one you will use for real, with a different backend name:

```bash
uv run decoherence-lab run --circuit grover --qubits 3 --marked 101 --backend fake_torino --shots 2000 --confirm
```

Output of that command (**local noise model**, not real hardware, 2000 shots):

```
Circuit:          grover, 3 qubits, marked item 101, 2 round(s)
Backend:          fake_torino (local noise model)
Shots:            2000
Transpiled depth: 134
Two-qubit gates:  37

Result from fake_torino (local noise model), 2000 shots:
  101  1637
  111  74
  100  70
  ...
Marked item 101 measured in 81.8% of shots.
Not saved: this was a local rehearsal. Use --output-dir to keep it.
```

This exercises the real code path end to end: the same transpiler and the
same `SamplerV2` interface. It costs nothing and needs no account. If the
rehearsal says the answer will be buried in noise, the real device will not
do better.

### 3. Dry run against the real device

Put your IBM token in `.env` (copy [`.env.example`](../../.env.example)).
Then:

```bash
uv run decoherence-lab run --circuit grover --qubits 3 --marked 101 --backend least_busy --shots 1000
```

Without `--confirm` this **submits nothing**. It connects, picks the real
device with the shortest queue, transpiles for it, and prints the depth and
two-qubit gate count. Read those two numbers. From note 4: compound the
device's two-qubit error over that many gates and you have your expected
success before spending a second.

The runner refuses more than 10,000 shots per job, and warns when a circuit
has more than 100 two-qubit gates.

### 4. Run it

Add `--confirm` to the same command. The job ID is saved to `results/`
immediately, before waiting. If the wait is interrupted (a long queue, a
closed laptop), the job still runs. Fetch it later with:

```bash
uv run decoherence-lab collect
```

### 5. Compare

Commit the new file in `results/`. Section 6 of the app then shows that run
next to the exact probabilities, and section 5 adds it as a fourth bar
beside the noise models.

## How many shots to buy

From note 3, the scatter on a measured fraction is √(p·(1−p)/shots). For a
result near 80%:

| Shots | Scatter |
|---|---|
| 500 | ± 1.8 points |
| 1,000 | ± 1.3 points |
| 2,000 | ± 0.9 points |
| 4,000 | ± 0.6 points |

The noise model predicts about 80% for 3 qubits against 94.5% in theory, a
gap of 14 points. 1,000 shots resolves that many times over. Buying 4,000
would cost four times the device time to sharpen a number that is already
clear.

## What to expect, and what would be interesting

Predictions from note 4's noise models, to be checked against the real
device:

| Grover on | Exact | Noise model says | A real result is interesting if… |
|---|---|---|---|
| 2 qubits | 100% | about 97% | it is well below 95% |
| 3 qubits | 94.5% | about 75 to 80% | it differs from the model by more than a few points |
| 4 qubits | 96.1% | about 40 to 50% | it is anywhere near the model at all |

A real device usually does somewhat worse than its noise model, because the
model leaves out effects such as neighbouring qubits disturbing each other
and drift since the last calibration. The size of that gap is the finding.

## Honesty rules the code enforces

- `results/` holds real-hardware runs only. A rehearsal is not saved there
  unless you name a directory yourself, and its file says
  `"source": "local noise model"`.
- Section 6 of the app shows a run only if its file says
  `"source": "real hardware"` and it is for exactly the circuit on screen.
  With no such file it shows a message, never a simulated stand-in.
- The tests replace the IBM connection with a stub, and a shared fixture
  makes any unmocked connection attempt fail. CI has no token.

## Words introduced here

| Word | Meaning |
|------|---------|
| backend | one quantum device (or a simulator standing in for one) |
| job | one submission of circuits to a backend, identified by a job ID |
| queue | the wait before a job runs |
| sampler | the Qiskit interface that runs circuits and returns counts |
| QPU time | time the device spends on your job; the thing the free plan rations |
| dry run | planning a job and reporting its cost without submitting it |
| rehearsal | running the real code path against a local noise model |
