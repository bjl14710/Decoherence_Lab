# 4. Noise and decoherence

*Added with the ideal-vs-noisy comparison. Code:
[`noise.py`](../../src/decoherence_lab/noise.py),
[`metrics.py`](../../src/decoherence_lab/metrics.py). Assumes notes 1 to 3.*

Every number here is **simulated** on a laptop with Qiskit Aer 0.18.4, using
4000 shots and seed 1. Nothing in this note comes from real hardware. The
"device" rows use noise models that ship with `qiskit-ibm-runtime` 0.53.0:
frozen snapshots of real IBM devices, called *fake backends*. The last
section shows how to reproduce everything.

## What "noise" means

Notes 1 to 3 assumed every gate does exactly what its matrix says. A real
qubit is a physical object (on IBM devices, a tiny superconducting circuit
kept near absolute zero) and three things go wrong:

| Kind | What happens | When |
|------|--------------|------|
| **Gate error** | The gate applies a slightly wrong matrix, or disturbs the qubit | every gate |
| **Readout error** | The qubit was 1 but the electronics report 0, or the reverse | every measurement |
| **Decoherence** | The qubit loses its state just by waiting | all the time |

### Decoherence, the one the project is named after

A qubit only holds its state for a limited time. Two numbers describe this:

- **T1** (relaxation): how long before a 1 decays to 0, like a charged
  capacitor leaking.
- **T2** (dephasing): how long before the *relative phase* between
  amplitudes is scrambled. Remember from note 2 that Grover's oracle stores
  its mark as a minus sign. T2 is how long that minus sign survives.

So a circuit is a race: all the gates have to finish while the qubits still
remember what they were doing.

### What the snapshots say (median values)

| | `fake_torino` (133 qubits) | `fake_brisbane` (127 qubits) |
|---|---|---|
| Two-qubit gate | `cz`, 0.42% error, 68 ns | `ecr`, 0.77% error, 660 ns |
| One-qubit gate (`sx`) | 0.027% error, 32 ns | 0.024% error, 60 ns |
| Readout | 2.3% error, 1560 ns | 2.0% error, 1300 ns |
| T1 / T2 | 185 µs / 141 µs | 232 µs / 150 µs |

Read off the pattern, because it drives everything below: **two-qubit gates
are about 15 to 30 times worse than one-qubit gates, and a single readout
is worse than any gate.**

## Why the device runs a different, longer circuit

Our 3-qubit Grover circuit has 35 gates. A real device cannot run it as
written, for two reasons.

**1. Native gates.** A device implements only a handful of gates directly.
`fake_torino` has `rz`, `sx`, `x` and `cz`. There is no H and no 3-qubit
gate. Everything else must be rewritten in those four. A 3-qubit sign flip
(`mcz`) alone becomes several `cz` gates plus many one-qubit gates.

**2. Connectivity.** A two-qubit gate only works between qubits that are
physically wired together, and each qubit has just two or three neighbours.
If the circuit needs a gate between qubits that are not neighbours, extra
gates are inserted to shuffle the states along the chip first.

The tool that does this rewriting is the **transpiler**. Think of it as a
compiler targeting an instruction set: correct output, but longer.

What it costs, counting only the expensive gates:

| Grover on | Gates as written | Multi-qubit gates as written | Two-qubit gates, any-to-any wiring | Two-qubit gates on `fake_torino` | Depth on `fake_torino` |
|---|---|---|---|---|---|
| 2 qubits | 12 | 2 | 2 | 2 | 10 |
| 3 qubits | 35 | 4 | 24 | 37 | 134 |
| 4 qubits | 64 | 6 | 84 | 161 | 507 |

**Depth** is the number of time steps: gates on different qubits can share a
step. It is the length of the race against T1 and T2.

Two things to notice:

- On `fake_torino`, going from 2 to 3 qubits multiplies the two-qubit gates
  by about 18. A 3-qubit sign flip is far more expensive than it looks on
  paper.
- Comparing the two "two-qubit gates" columns for 3 qubits (24 against 37)
  isolates the price of limited wiring: 13 extra gates just for moving
  states around.

## What the noise does to the answer

Chance of measuring the marked item:

| Grover on | Exact | Ideal, sampled | Custom noise | `fake_torino` | `fake_brisbane` | Blind guess |
|---|---|---|---|---|---|---|
| 2 qubits | 1.000 | 1.000 | 0.943 | 0.974 | 0.957 | 0.250 |
| 3 qubits | 0.945 | 0.944 | 0.736 | 0.804 | 0.742 | 0.125 |
| 4 qubits | 0.961 | 0.958 | 0.468 | 0.518 | 0.415 | 0.063 |

"Custom noise" is a three-number model on any-to-any wiring: 0.1% error per
one-qubit gate, 1% per two-qubit gate, 2% per readout.

In theory more qubits means a *higher* success rate after the right number
of rounds. With noise the trend reverses: the circuit grows faster than the
algorithm improves. At 4 qubits roughly half the shots are wrong.

### A back-of-envelope check

You can predict the custom-noise column without a simulator. If each
two-qubit gate fails 1% of the time, the chance that *none* of them fails
is 0.99 to the power of the gate count:

```
3 qubits: 0.99^24 = 0.79          simulated: 0.736 (down from 0.945)
4 qubits: 0.99^84 = 0.43          simulated: 0.468 (down from 0.961)
```

The estimate is crude. It ignores readout and one-qubit errors, and a failed
gate does not always ruin the result. But it gets the size right, and it
is the mental model to keep: **count the two-qubit gates and compound the
error.** It is also why the hardware runner (next change) prints the
two-qubit gate count before it lets you spend any device time.

### Readout error on its own

Take the Bell state, which should only ever give `00` or `11`, and switch on
nothing but a 10% readout error:

```
{'00': 1602, '11': 1655, '01': 374, '10': 369}      (simulated, 4000 shots)
```

743 wrong answers, 18.6%. Expected: exactly one of the two bits is misread
with chance 2 × 0.1 × 0.9 = 18%. The quantum state was perfect. Only the
reporting was wrong. That is why readout error is treated separately, and
why it can be partly corrected after the fact.

## Scoring a result: two distance measures

"Success probability" only makes sense when there is one right answer. For
any circuit, compare the whole measured distribution with the exact one.

**Total variation distance** (0 = identical, 1 = nothing in common): half
the sum of the absolute differences.

```
exact    {0: 0.5, 1: 0.5}
measured {0: 0.9, 1: 0.1}

distance = ½ · (|0.5 − 0.9| + |0.5 − 0.1|) = 0.4
```

It has a plain meaning: the fraction of shots you would have to move to
turn one distribution into the other.

**Hellinger fidelity** (1 = identical, 0 = nothing in common):

```
fidelity = (√(0.5 · 0.9) + √(0.5 · 0.1))² = (0.671 + 0.224)² = 0.8
```

It is the one Qiskit reports, and it is gentler on small differences.

For 3-qubit Grover:

| Run | Distance from exact | Fidelity to exact |
|---|---|---|
| ideal, sampled | 0.005 | 1.000 |
| custom noise | 0.210 | 0.908 |
| `fake_torino` | 0.141 | 0.950 |
| `fake_brisbane` | 0.204 | 0.911 |

The first row matters most. An ideal simulation still shows a distance of
0.005, purely from shot noise (note 3). That is the **noise floor of the
measurement**. A device result with a distance near 0.005 would be
indistinguishable from perfect. A distance of 0.14 is 28 times the floor,
so it is real.

## What this predicts for real hardware

- 2 qubits should work nearly perfectly.
- 3 qubits should clearly find the answer, somewhere around 75 to 80%.
- 4 qubits should be visibly degraded, around half.

These are predictions from a model, not results. A noise model built from
calibration data leaves things out: errors that depend on what neighbouring
qubits are doing, drift since the snapshot was taken, and more. The next
change runs the real thing and compares.

## Reproduce the numbers in this note

```bash
uv run python -c "
from decoherence_lab import metrics, noise
from decoherence_lab.grover import grover_circuit
from decoherence_lab.statevector import bitstring, probabilities

for n, marked in ((2, 3), (3, 5), (4, 11)):
    circuit = grover_circuit(n, marked)
    exact = {bitstring(i, n): float(p) for i, p in enumerate(probabilities(circuit.final_state()))}
    runs = [
        noise.run_ideal(circuit, 4000, 1),
        noise.run_custom_noise(circuit, 4000, 1, one_qubit_error=0.001, two_qubit_error=0.01, readout_error=0.02),
        noise.run_fake_backend(circuit, 'FakeTorino', 4000, 1),
        noise.run_fake_backend(circuit, 'FakeBrisbane', 4000, 1),
    ]
    for run in runs:
        print(n, run.label, run.depth, run.two_qubit_gates,
              round(metrics.success_probability(run.counts, bitstring(marked, n)), 3),
              round(metrics.total_variation_distance(run.counts, exact), 3),
              round(metrics.hellinger_fidelity(run.counts, exact), 3))
"
```

Or switch on "Run the noise comparison" in section 5 of the app.

## Words introduced here

| Word | Meaning |
|------|---------|
| noise | anything that makes the device do something other than the ideal circuit |
| gate error | the chance a gate goes wrong |
| readout error | the chance a measurement reports the wrong bit |
| decoherence | a qubit losing its state over time |
| T1 | how long a 1 lasts before decaying to 0 |
| T2 | how long a relative phase lasts |
| depolarizing noise | a simple error model: with some chance, replace the qubit with a random one |
| native gates | the few gates a device implements directly |
| connectivity | which pairs of qubits can interact directly |
| transpile | rewrite a circuit using only a device's native gates and connections |
| depth | the number of time steps in a circuit |
| fake backend | a saved snapshot of a real device's gates, wiring and error rates |
| total variation distance | how far apart two distributions are, 0 to 1 |
| Hellinger fidelity | how alike two distributions are, 0 to 1 |
