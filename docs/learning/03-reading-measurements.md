# 3. Reading the charts: amplitudes, probabilities and shot noise

*Added with the plots and the interactive app. Code:
[`plots.py`](../../src/decoherence_lab/plots.py), [`app/main.py`](../../app/main.py).
Assumes notes [1](01-qubits-gates-and-the-state-vector.md) and
[2](02-grovers-search.md).*

The app shows three kinds of chart. They answer three different questions,
and mixing them up is the most common way to misread a quantum result.

| Chart | Question it answers | Can you see it on real hardware? |
|-------|--------------------|----------------------------------|
| Amplitudes | What is the state, sign and all? | **No.** Only a simulator can show it. |
| Probabilities | What are the exact odds of each result? | No. You can only estimate them. |
| Measured counts | What did we actually get from N runs? | **Yes.** This is all a device gives you. |

## Amplitudes: the part you never get to see

The amplitude chart is the simulator's private view. It is the only place
where a minus sign is visible.

Step the app to **oracle 1** in Grover's search and compare the two charts
side by side. The marked item's amplitude bar points *down*. Its probability
bar is the same height as all the others. A measurement at that moment would
tell you nothing about which item is marked.

That is why a quantum algorithm cannot stop after the oracle. The
information exists, but in a form (a sign) that measurement cannot read. The
diffuser's whole job is to convert it into a form (a size) that measurement
can read.

## Probabilities: exact, but only in theory

Probability = amplitude², so this chart is fully determined by the first
one. It throws away the signs.

It is still not something you observe. It is what the counts would converge
to with infinitely many shots.

## Counts: what you actually get, and shot noise

A real device gives one bitstring per run. You run the circuit many times
and count. In the app's "Measure" section the bars are the counts and the
short black lines are the exact expectation, `probability × shots`.

The bars never sit exactly on the lines. This scatter is called **shot
noise**. It has nothing to do with imperfect hardware: it is the same
scatter you get tossing a fair coin 1000 times and not getting exactly 500
heads.

Here is the fraction of shots that returned the marked item for 3-qubit
Grover (exact value 0.9453), for five different seeds at each shot count
(simulated):

| Shots | Five runs | Typical scatter |
|-------|-----------|-----------------|
| 100 | 0.940, 0.950, 0.970, 0.920, 0.960 | ± 0.023 |
| 1,000 | 0.940, 0.948, 0.953, 0.940, 0.948 | ± 0.007 |
| 10,000 | 0.946, 0.945, 0.943, 0.947, 0.948 | ± 0.002 |
| 100,000 | 0.946, 0.945, 0.946, 0.943, 0.945 | ± 0.0007 |

The "typical scatter" column is the standard deviation, computed from

```
scatter = √( p · (1 − p) / shots )         with p = 0.9453
```

**The rule to remember: 100 times more shots buys only 10 times less
scatter.** The scatter shrinks like 1/√shots.

### Why this matters for the hardware budget

Shots cost real time on a real device, and this project has only minutes of
it per month. The table says what to buy:

- To tell 94.5% from 90% you need the scatter well under 4.5 points. 1,000
  shots (± 0.7 points) is plenty.
- To tell 94.5% from 94.0% you would need about 100,000 shots.

So before a hardware run, decide how small a difference you need to see, and
pick the shot count from the formula. More than that is wasted budget.

### Shot noise is not hardware noise

Later notes compare an ideal simulation against a noisy one. When two count
charts differ, there are two possible reasons:

1. **Shot noise.** Random, shrinks with more shots, present even in a
   perfect simulation.
2. **Hardware noise.** A real shift in the probabilities themselves. More
   shots does not remove it; it only measures it more precisely.

A difference smaller than the "typical scatter" above is not evidence of
anything.

## Global phase, seen in the app

Step to **diffuser 1** for 2-qubit Grover. The amplitude chart shows the
marked item at −1, not +1, while the probability chart shows 100%. That is
the global phase from [note 2](02-grovers-search.md): a factor on every
amplitude at once, invisible to any measurement.

## Reproduce the table in this note

```bash
uv run python -c "
from decoherence_lab.grover import grover_circuit
from decoherence_lab.statevector import sample
state = grover_circuit(3, 0b101).final_state()
for shots in (100, 1000, 10000, 100000):
    print(shots, [sample(state, shots, seed=s).get('101', 0) / shots for s in range(1, 6)])
"
```

## Words introduced here

| Word | Meaning |
|------|---------|
| counts | how many times each bitstring was measured |
| shot noise | random scatter in the counts from having a finite number of shots |
| standard deviation | the typical size of that scatter |
