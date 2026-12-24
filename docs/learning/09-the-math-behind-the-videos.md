# 9. Phase, angles, noise, checks and rhythms

> Everything here is **simulated**. The numbers are from `tools/video_data.py`, run
> on 2026-12-23, and `tests/test_video_data.py` checks them. To print the short
> ones: `uv run python tools/video_data.py phase build/video` (or `angle`, `noise`,
> `code`, `shor`).

Each section goes with one [narrated video](../videos/README.md), and stands on its
own as a summary.

## 1. Phase: an amplitude is an arrow

Notes 1 and 2 used amplitudes that are plus or minus. In full, an amplitude is a
**complex number**: an arrow with a length and a direction. The length squared is the
chance. The direction is the **phase**. Multiplying by *i* turns the arrow by 90°, so
*i* × *i* is a half turn, which is −1.

A qubit has two arrows. Turning both by the same angle changes nothing you can
measure (**global phase**). Turning one of them does (**relative phase**).

| State | Amplitudes | Measure now | Hadamard, then measure |
|---|---|---|---|
| plus | 0.71, 0.71 | 50 / 50 | always 0 |
| minus | 0.71, −0.71 | 50 / 50 | always 1 |

The **Bloch sphere** is a map of one qubit. Height shows the split between 0 (north)
and 1 (south), and the way around shows the relative phase. A gate is a turn of the
sphere: X is a half turn about the x axis, S is 90° about the vertical axis, T is 45°.
In hardware, the phase of the microwave pulse picks the axis (note 6).

**Usual confusion:** the sphere is not a picture of the qubit, and two entangled
qubits do not fit on two spheres.

## 2. Grover's angle

Seven of the eight amplitudes are always equal, so two numbers describe the state: how
much is on the marked answer, and how much is on the rest. That is one arrow in a
plane. It starts at 20.7°, because its height is 1/√8.

Flipping the marked sign mirrors the arrow in the flat axis. Mirroring around the
average mirrors it in the starting line. Two mirrors 20.7° apart make a turn of 41.4°,
every round:

| Rounds | Angle | Chance = sin² of the angle |
|---|---|---|
| 0 | 20.7° | 12.5% |
| 1 | 62.1° | 78.1% |
| 2 | 103.5° | 94.5% |
| 3 | 144.9° | 33.0% |

The target is 90°, so round 2 is closest and round 3 goes past it. For 1,048,576
answers, the best is 804 rounds.

## 3. Noise: the density matrix, T1 and T2

A superposition and a hidden coin flip both measure 50 / 50, but only the
superposition becomes "always 0" after a Hadamard. A list of amplitudes cannot
describe the coin. A **density matrix** can:

```
superposition          coin
0.5  0.5               0.5  0
0.5  0.5               0    0.5
```

The diagonal holds the chances. The corners say how well the phase is kept. If half of
the runs have phase plus and half have minus, the corners average to zero. That is
**decoherence**.

- **T1**: a 1 loses its energy. After T1 (20 µs in the virtual qubit), 37% are left.
- **T2**: the phase drifts apart between runs. After T2 (15 µs), 37% of the corner is
  left. T2 is at most 2 × T1, because losing the energy also loses the phase.

## 4. Finding an error without reading the qubit

Copying an unknown qubit is impossible, but it can be **spread** over three:
0.6|0⟩ + 0.8|1⟩ becomes 0.6|000⟩ + 0.8|111⟩. Then ask only whether two neighbours
agree. In both parts they do, so the answer says nothing about 0.6 and 0.8, and leaves
them alone.

| Left = middle? | Middle = right? | What flipped |
|---|---|---|
| same | same | nothing |
| different | same | left |
| same | different | right |
| different | different | middle |

A small unwanted turn is a mix of "fine" and "flipped". Reading the checks forces one
of the two, so it becomes no error or a full one. The code fails when two or more
qubits flip: with a 10% chance each, that is 2.8%; at 1%, 0.03%; at 50%, no gain.

Two limits: this code does not see a sign flip, and the numbers assume that the checks
themselves are perfect. Real codes, such as the surface code, handle both.

## 5. Shor's algorithm: find the rhythm

Powers of 7, keeping the remainder after dividing by 15, go 1, 7, 4, 13, 1, 7, 4, 13…
The **period** is 4. Half of it gives 7² = 49, and the neighbours 48 and 50 share the
factors 3 and 5 with 15. The hard part, for large numbers, is the period.

A quantum computer holds all the steps at once. Reading one remainder leaves a comb of
steps, such as 2, 6, 10, 14. Measuring the comb gives one random tooth, which is no
help. The **quantum Fourier transform** draws one arrow per tooth for each possible
rhythm. With the wrong rhythm the arrows cancel, with the right one they add. Only 0,
4, 8 and 12 remain, wherever the comb started. 12/16 is 3/4, and the 4 is the period.

**Usual confusion:** you never see the whole spectrum. Each run gives one sample.

The simulation writes the multiplication down as a table. Building it from gates is
the expensive part on a real machine, so this is a demonstration of the maths, not a
factoring program.

## Check yourself

1. Two states both measure 50 / 50. How can you tell whether they are the same?
2. Why can Grover's search not slow down as it gets close to 90°?
3. Which part of the density matrix does T2 shrink?
4. Check A says "different" and check B says "same". Which qubit flipped, and what did
   you learn about 0.6 and 0.8?
5. You read 8 out of 16. Which period does that suggest, and why does it fail?
