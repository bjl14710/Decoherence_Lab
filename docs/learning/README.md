# Learning notes

Each change to this project adds one short note here explaining the quantum
idea it implements. They are written for an engineer with no physics
background, and they follow three rules:

1. **Plain language first.** A term is defined the first time it is used.
2. **Real numbers.** Every idea comes with a small worked example you can
   check by hand.
3. **Nothing invented.** Any number or plot in a note comes from running the
   code in this repository, and the note says how to reproduce it.

## Notes

| # | Note | Added in |
|---|------|----------|
| 1 | [Qubits, gates and the state vector](01-qubits-gates-and-the-state-vector.md) | MR 2 |
| 2 | [Grover's search](02-grovers-search.md) | MR 3 |
| 3 | [Reading the charts: amplitudes, probabilities and shot noise](03-reading-measurements.md) | MR 4 |
| 4 | [Noise and decoherence](04-noise-and-decoherence.md) | MR 5 |
| 5 | [Running on real hardware](05-running-on-real-hardware.md) | MR 6 |
| 6 | [A qubit gate is a radio pulse: NCO, I/Q and fixed point](06-a-qubit-gate-is-a-radio-pulse.md) | C1a |
| 7 | [The virtual qubit and how we read it](07-the-virtual-qubit-and-readout.md) | C1b |
| 8 | [Checking hardware against a model: the phase accumulator in VHDL](08-checking-hardware-against-a-model.md) | C2 |
| 9 | [Phase, angles, noise, checks and rhythms: the maths behind the videos](09-the-math-behind-the-videos.md) | V2 |

## Reading order

Read them in number order. Each one assumes only the notes before it.

Prefer to watch first? Narrated videos cover the first maths (notes 1 and 2), the
control electronics (notes 6 to 8) and five further topics (note 9):
[docs/videos/](../videos/README.md).

Interactive lessons made by `/teach` are in [lessons/](lessons/); progress is
tracked in [PROGRESS.md](PROGRESS.md).
