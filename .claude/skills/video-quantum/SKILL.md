---
name: video-quantum
description: Props, scenes and rules for narrated videos about quantum computing - amplitudes, gates, interference, entanglement, Grover's search - and about the control electronics (FPGA, NCO, pulses, readout, decoders). Use together with narrated-video (or /video) whenever such a video is made.
---

# Quantum and control-electronics videos

An add-on to the `narrated-video` skill in the owner's `claude_helper_setup`
repository, which has the voice, the `nv.py` tool and the general rules. If it is
not installed, say so; do not fall back to another voice.

```bash
python3 $NV new docs/learning/videos/NNNN-topic quantum     # copies scenes/ below
uv run python tools/video_data.py <maths folder> <fpga folder>   # data/math.js, data/fpga.js
```

`examples/` has the two storyboards that use these scenes (published in
`docs/videos/`). Copy a `scene(...)` call from there: it shows every cue the scene
takes. `examples/app_shots.js` takes the screenshots for `app.html`.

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

`quantum.js` has the props: `bars` (signed), `card`, `cross`, `chip`, `qubit`,
`fridge`. Load it after `props.js`.

## What to get right

- **Numbers come from a run.** Add what you need to `tools/video_data.py`, never a
  typed-in result. Say "simulated" aloud, and in the source line of each scene.
- **Undo the overall minus sign.** Each Grover diffuser circuit multiplies the whole
  state by −1. It is harmless, but on screen it looks like a mistake. The recorder
  removes it, and `app.html` skips the two screenshots that show it.
- **Same scale for bars that are compared.** 0.8 and 64% stand next to each other.
- **"Tries every answer at once" is wrong.** Say what does the work: wrong answers
  cancel.
- **Real amplitudes only** is a simplification. Say so if phase is left out.
- **Outside numbers need the paper**, with what they exclude: a latency "of the
  electronics only", a decoder time "on average, 8 qubits".
- An FPGA does no quantum computing, and it is not the only way to decode.
- Bitstrings are little-endian: the right character is qubit 0. Say "right qubit".
