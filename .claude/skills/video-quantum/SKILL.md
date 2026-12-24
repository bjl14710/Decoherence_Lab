---
name: video-quantum
description: Props, scenes and rules for narrated videos about quantum computing - amplitudes, phase and the Bloch sphere, gates, interference, entanglement, Grover's search, noise (density matrices, T1, T2), error correction, Shor's algorithm and the Fourier transform - and about the control electronics (FPGA, NCO, pulses, readout, decoders). Use together with narrated-video (or /video) whenever such a video is made.
---

# Quantum and control-electronics videos

An add-on to the `narrated-video` skill in the owner's `claude_helper_setup`
repository, which has the voice, the `nv.py` tool and the general rules. If it is
not installed, say so; do not fall back to another voice.

```bash
python3 $NV new docs/learning/videos/NNNN-topic quantum     # copies scenes/ below
uv run python tools/video_data.py NAME <video folder>       # math fpga phase angle noise code shor
```

`examples/` has the storyboards that use these scenes (published in
`docs/videos/`). Copy a `scene(...)` call from there: it shows every cue the scene
takes. `examples/app_shots.js` takes the screenshots for `app.html`,
and `examples/app_shots_rounds_noise.js` those for `shot.html`.

## Scenes

| Maths | Shows | | Control | Shows |
|---|---|---|---|---|
| `amp` | two amplitudes as an arrow, squared into chances | | `rack` | control rack, fridge, pulse down, echo back |
| `sign` | +0.8 and −0.8 give the same chance | | `fabric` | processor steps next to FPGA wiring |
| `gate` | 2×2 matrix times a qubit, row by row (all text is data) | | `timing` | T1 decay; jittery and exact pulse starts |
| `two` | H then CNOT on a list of four amplitudes | | `osc` | phase accumulator as a clock hand, with its sine |
| `ent` | first × last against middle × middle | | `pulse` | envelope, carrier and the qubit turning |
| `grover` | signed bars moving between recorded stages | | `read` | one noisy shot, then running totals |
| `app` | screenshots of the project's app | | `blobs` | two clouds, a threshold, the fidelity |
| `wall` | 10, 30 and 50 qubits in memory | | `react` | measure, decide, act; RFSoC chip |
| `myth` | "tries everything at once", corrected | | `queue` | decoder that keeps up or falls behind |
| `hook` | the four pieces as cards | | `limits` | conductor, not orchestra; custom chips |

These draw one topic each, in the order its storyboard uses them:

| Storyboard | Scenes |
|---|---|
| `phase-bloch-sphere` | `dial` amplitude as an arrow · `times_i` i as a quarter turn · `relative` global and relative phase · `fringe` H, phase, H · `axis` two pulses, two axes · `limits3` where the globe stops |
| `grover-angle` | `rounds` chance per round · `plane` eight bars to one arrow · `formula` angle to chance · `big` a million answers |
| `noise-t1-t2` | `eaten` ideal and noisy bars · `rho` density matrices · `average` corners cancel · `decay` T1 · `fan` T2 · `inside` into the Bloch sphere · `race` steps on paper and on the chip |
| `error-correction` | `riddle` · `copies` voting · `encode` · `ask` the right question · `check` one check, then two · `error` · `table` the four answers · `small` a small turn · `rate` when it pays off · `blind` its limits |
| `shor-fourier` | `lock` · `powers` the loop of remainders · `factors` · `steps16` · `comb` · `winding` arrows cancel or add · `peaks` · `fraction` · `circuit` · `honest` real key sizes |
| `what-is-decoherence-lab` | `ladder` calculate, predict, run · `name` decoherence · `journey` a job on real hardware · `score` calculated, predicted and real side by side |

Six scenes take everything from the storyboard, so use them for new topics:
`sphere` (a state turning on the Bloch sphere), `turn2d` (arrows, mirrors and angles
on a plane), `pair` (two qubits, measured before and after a gate), `term` (lines of
Python with their recorded output), `shot` (a screenshot, zoom and frames) and `tour` (several screenshots in turn).

`quantum.js` has the props: `bars` (signed), `card`, `cross`, `chip`, `qubit`,
`fridge`, `dial`, `globe` with `turn`, `path` and `ball`, `chart` with `line` and
`dot`, `mat` (2×2 table), `notes`. Load it after `props.js`.

## The tour video and the real run

`examples/what-is-decoherence-lab.py` looks in `results/` for a finished real-hardware
run of Grover's search (3 qubits, marked 101). With one, it tells what that chip
measured. Without one, it says that the run has not happened. After a new run: retake the
screenshots with `examples/app_shots_tour.js`, then `voice`, `render`, `check`, `join`.

## What to get right

- **Numbers come from a run.** Add what you need to `tools/video_data.py`, never a
  typed-in result. Say "simulated" aloud, and in the source line of each scene.
- **`term` shows recorded lines only.** Add them to a `session(...)` in
  `tools/video_data.py` and copy the printed output into the storyboard.
- **Pin spoken numbers** in `tests/test_video_data.py`.
- **`code(...)` uses line numbers.** Check them again after any edit to that file.
- **Undo the overall minus sign.** Each Grover diffuser circuit multiplies the whole
  state by −1. It is harmless, but on screen it looks like a mistake. The recorder
  removes it, and `app.html` skips the two screenshots that show it.
- **Same scale for bars that are compared.** 0.8 and 64% stand next to each other.
- **"Tries every answer at once" is wrong.** Say what does the work: wrong answers
  cancel.
- **The phase of a wave is not a delay.** An offset of +90° starts further along.
- **The three-qubit code only sees flips**, and `rate` assumes perfect checks.
- **Factoring 15 here is a demonstration**: the multiplication is a table.
- **Real amplitudes only** is a simplification. Say so if phase is left out.
- **Outside numbers need the paper**, with what they exclude: a latency "of the
  electronics only", a decoder time "on average, 8 qubits".
- An FPGA does no quantum computing, and it is not the only way to decode.
- Bitstrings are little-endian: the right character is qubit 0. Say "right qubit".
