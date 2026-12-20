# 2. Grover's search

*Added with Grover's algorithm. Code: [`grover.py`](../../src/decoherence_lab/grover.py).
Assumes [note 1](01-qubits-gates-and-the-state-vector.md).*

All amplitudes and probabilities below were produced by this repository's
simulator. The last section shows how to reproduce them.

## The problem

You have N items and a function that says "yes" for exactly one of them, the
**marked item**. You can only ask the function; you cannot look inside it.

- Classically you try items one by one: about N/2 tries on average.
- Grover's search needs about √N tries.

For N = 1,000,000 that is 500,000 against roughly 785. At the sizes this
project runs (N = 4, 8 or 16) there is no practical gain. The point here is
to see *how* it works, on numbers small enough to check by hand.

## The idea: amplitude amplification

From note 1: the chance of measuring a bitstring is its amplitude squared,
and amplitudes can be negative. Grover's search uses both facts.

1. **Start even.** Give every item the same amplitude.
2. **Mark with a minus sign.** Flip the sign of the marked item's amplitude.
   Its probability is unchanged, because (−a)² = a². The mark is invisible to
   a measurement at this point.
3. **Reflect about the average.** Replace every amplitude *a* by
   `2 · average − a`. This is the step that turns the hidden sign into a
   visible difference in size.
4. Repeat steps 2 and 3 the right number of times, then measure.

Step 2 is called the **oracle**. Step 3 is called the **diffuser**. One
oracle plus one diffuser is one **round** (or iteration).

Why does reflecting help? After the sign flip, the marked amplitude sits far
*below* the average and the others sit slightly *above* it. Reflecting about
the average throws the marked one far above and pulls the others down.

## Worked example: 2 qubits, marked item `11`

N = 4 items: `00`, `01`, `10`, `11`.

| Stage | 00 | 01 | 10 | 11 | What happened |
|-------|----|----|----|----|---------------|
| start | 1 | 0 | 0 | 0 | all qubits are 0 |
| superposition | 0.5 | 0.5 | 0.5 | 0.5 | H on every qubit |
| oracle | 0.5 | 0.5 | 0.5 | **−0.5** | sign of `11` flipped |
| diffuser | 0 | 0 | 0 | **1** | reflected about the average |

The diffuser row by hand:

```
average = (0.5 + 0.5 + 0.5 − 0.5) / 4 = 0.25

unmarked:  2 · 0.25 − 0.5    = 0
marked:    2 · 0.25 − (−0.5) = 1
```

One round, and the marked item has probability 1² = **100%**. With N = 4 the
numbers happen to work out exactly. A test checks this for all four possible
marked items.

### A detail you will see in the simulator: an overall minus sign

Run this in the simulator and the last row is `[0, 0, 0, −1]`, not
`[0, 0, 0, 1]`. The circuit that implements the diffuser produces every
amplitude multiplied by −1.

This changes nothing you can measure. Multiplying *every* amplitude by the
same number of size 1 is called a **global phase**, and since probabilities
are amplitudes squared, it cancels out. Only a sign difference *between*
amplitudes matters (a **relative phase**), and that is exactly what the
oracle creates. Removing the global −1 would cost extra gates for no
benefit, so the circuit leaves it in.

## Worked example: 3 qubits, marked item `101`

N = 8. Every amplitude starts at 1/√8 ≈ 0.3536. Signs below are written
without the global phase.

| Stage | each unmarked item | marked `101` | chance of measuring `101` |
|-------|-------------------|--------------|---------------------------|
| superposition | 0.3536 | 0.3536 | 12.5% |
| oracle 1 | 0.3536 | −0.3536 | 12.5% |
| diffuser 1 | 0.1768 | 0.8839 | 78.1% |
| oracle 2 | 0.1768 | −0.8839 | 78.1% |
| diffuser 2 | −0.0884 | 0.9723 | **94.5%** |

Round 1 by hand:

```
average = (7 · 0.3536 − 0.3536) / 8 = 0.2652

unmarked:  2 · 0.2652 − 0.3536    = 0.1768
marked:    2 · 0.2652 − (−0.3536) = 0.8839
```

After two rounds the chance is 0.9723² = 0.9453, which is exactly 121/128.
It is not 100%: for most N the rounds do not land exactly on the target.

## More rounds are not better

Probability of measuring the marked item on 3 qubits, by number of rounds:

| Rounds | 0 | 1 | 2 | 3 | 4 |
|--------|---|---|---|---|---|
| Chance | 12.5% | 78.1% | **94.5%** | 33.0% | 1.2% |

After the best point the probability falls again. The reason is that each
round is a *rotation* of the state by a fixed angle towards the marked item.
Keep rotating and you go past it.

Precisely: let θ = arcsin(1/√N). The state starts at angle θ from "no marked
item at all", and each round adds 2θ. After k rounds:

```
chance of success = sin²((2k + 1) · θ)
```

The best k brings the angle closest to 90°, which gives
k = floor(π/4 · √N): 1 round for 2 qubits, 2 for 3 qubits, 3 for 4 qubits.
That √N is where the speed-up comes from.

The tests compare the simulator against this formula for 0 to 6 rounds.

## How the circuit does it

The whole thing is built from H, X, and one gate from this change: **mcz**
(multi-controlled Z), which flips the sign of the single amplitude where
*every* qubit is 1.

**Oracle for a marked item that is not all-ones.** To mark `101`, apply X to
each qubit whose bit is 0 (here qubit 1). That temporarily renames `101` to
`111`. Apply mcz. Apply the same X gates again to undo the renaming. Net
effect: only `101` changed sign.

**Diffuser.** "Reflect about the average" is the same as "flip the sign of
everything except the uniform superposition". H on every qubit turns the
uniform superposition into `00…0`, so the diffuser is: H on all, flip the
sign around `00…0` (X on all, mcz, X on all), H on all.

Gate counts for the examples above: 12 gates for 2 qubits, 35 for 3 qubits,
64 for 4 qubits (marked item `1011`).

**What this hides.** Here mcz counts as one gate, and in the simulator it
is one matrix. Real hardware has no 3-qubit or 4-qubit gate. It has to build
mcz out of many two-qubit gates, and every one of them adds error. That gap
between "one gate on paper" and "dozens on the device" is the subject of
notes 4 and 5.

## What a measurement gives

1000 simulated shots of the 3-qubit circuit, seed 1:

```
{'000': 8, '001': 13, '010': 5, '011': 13, '100': 6, '101': 940, '110': 6, '111': 9}
```

940 of 1000 against an expected 945. The other 60 are not errors in the
simulator: the algorithm itself is only 94.5% sure. Keep this in mind when
real-hardware results come in. Some wrong answers are built in, and only
the excess beyond that is noise.

## Reproduce the numbers in this note

```bash
uv run python -c "
from decoherence_lab.grover import grover_circuit, success_probability
from decoherence_lab.statevector import sample
for n, marked in ((2, 0b11), (3, 0b101)):
    circuit = grover_circuit(n, marked)
    for label, state in circuit.run_stages():
        print(f'{label:14}', state.real.round(4))
print([round(success_probability(3, k), 3) for k in range(5)])
print(sample(grover_circuit(3, 0b101).final_state(), shots=1000, seed=1))
"
```

## Words introduced here

| Word | Meaning |
|------|---------|
| marked item | the one input the search is looking for |
| oracle | the step that flips the sign of the marked item's amplitude |
| diffuser | the step that reflects every amplitude about the average |
| round / iteration | one oracle followed by one diffuser |
| amplitude amplification | growing one amplitude at the expense of the others by repeated rounds |
| global phase | the same factor on every amplitude; cannot be measured |
| relative phase | a phase difference between amplitudes; this is what interference acts on |
| mcz | multi-controlled Z: sign flip on the all-ones state |
