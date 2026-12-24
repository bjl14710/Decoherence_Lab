# Narrated videos

Short videos that explain the ideas behind this project. The voice is generated on
the computer that made them, and every scene is drawn by code. Each has a caption
file (`.srt`) next to it.

| Video | What it covers | Length | Made |
|---|---|---|---|
| [The math inside a quantum computer](quantum-math.mp4) | Amplitudes and chances, a gate as a matrix, interference, entanglement, then all four in Grover's search | 5:10 | 2026-12-23 |
| [How FPGAs are used in quantum computers](fpga-control.mp4) | What an FPGA is, why timing matters, making a pulse, reading a qubit, reacting, error correction, and where FPGAs stop | 4:56 | 2026-12-23 |
| [Phase and the Bloch sphere](phase-bloch-sphere.mp4) | An amplitude as an arrow, what *i* means, global and relative phase, gates as turns, and how a pulse picks its axis | 4:20 | 2026-12-23 |
| [Why Grover's search stops at round two](grover-angle.mp4) | Eight amplitudes as one arrow, two mirrors as one turn, the angle formula, longer lists | 3:34 | 2026-12-23 |
| [Noise: density matrices, T1 and T2](noise-t1-t2.mp4) | Superposition or coin flip, the density matrix, losing energy and losing phase, why short programs win | 3:57 | 2026-12-23 |
| [How to find an error without looking](error-correction.mp4) | Spreading one qubit over three, checks that compare neighbours, small errors, when it pays off, its limits | 4:11 | 2026-12-23 |
| [Shor's algorithm finds a rhythm](shor-fourier.mp4) | From factoring to a period, the quantum Fourier transform, reading the answer, how far away real keys are | 4:23 | 2026-12-23 |

Watch the maths in this order: the maths video, phase, Grover's angle, noise, error
correction, Shor. [Note 9](../learning/09-the-math-behind-the-videos.md) is the
written summary of the last five.

**Every result from this project in these videos is simulated.** None of them comes
from a real qubit or a real FPGA.

## Where the claims come from

### The math inside a quantum computer

| Claim | Source |
|---|---|
| The Hadamard gate, applied once and twice; the entangled pair 0.71, 0, 0, 0.71 | `tools/video_data.py`, which runs `gates.py` and `circuit.py` |
| Grover's search for 101: 12.5%, 78.1%, 94.5%, then 33.0% | `tools/video_data.py`; formula in [note 2](../learning/02-grovers-search.md) |
| 940 of 1000 shots | The app, and `tools/video_data.py`: 2 rounds, seed 1, simulated |
| "Tests check these gates against Qiskit" | `tests/test_against_qiskit.py` |
| 30 qubits need 17 GB, 50 qubits need 18 million GB | Calculated: 2ⁿ amplitudes × 16 bytes |

Left out on purpose: amplitudes can be complex numbers. The video uses only positive
and negative ones, and says so at the end. The phase video below adds them.

### How FPGAs are used in quantum computers

| Claim | Source |
|---|---|
| Many control systems use FPGAs | [industry-toolchain.md](../industry-toolchain.md#6-control-electronics) |
| Willow: energy lost in 68 µs on average (T1), a check round every 1.1 µs, a software decoder on a workstation | [arXiv 2408.13687](https://arxiv.org/abs/2408.13687) |
| 100 MHz from ten ticks at 1 billion per second | `tools/video_data.py`, which runs `control/nco.py` |
| The VHDL counter matches the Python model on every tick, in simulation | `tools/run_hdl_tests.py` |
| A 40 ns pulse gives 1 with 99.9%; half the size turns it half way; 10 MHz off gives 75% | `tools/video_data.py`: virtual qubit, no noise |
| Readout is right 99.5% of the time | `tools/video_data.py`: 2 × 2000 shots, seed 7, with the default simulated noise |
| QICK: about 200 ns through the electronics | [arXiv 2110.00557](https://arxiv.org/abs/2110.00557): 184 to 211 ns depending on the converter settings, added up from measured parts |
| Riverlane and Rigetti: decoder in an FPGA, under 1 µs per round | [arXiv 2410.05202](https://arxiv.org/abs/2410.05202): average, in an 8-qubit experiment |
| Riverlane's custom-chip decoder: 8 mW | [arXiv 2309.05558](https://arxiv.org/abs/2309.05558): a design, not a chip that was made |

Three things are this project's own simplification or view: the processor and FPGA
comparison (real processors also do some work in parallel), the drawings of early
and late pulses and of the growing queue, and the remark that being able to rewire
an FPGA is worth a lot while the field keeps changing.

### The five maths videos

Unless a row says otherwise, a number comes from `tools/video_data.py`, and
`tests/test_video_data.py` checks it.

| Video | Claim | Source |
|---|---|---|
| Phase | States, turns and the H, phase, H curve | the project's own simulator |
| Phase | Two half-size pulses, 90° apart, turn the qubit about different axes | `control/pulse.py` and `control/qubit.py`: virtual qubit |
| Grover | 20.7°, then 41.4° more each round; round 6 gives 99.98% | the simulator, stage by stage; screenshot of the app |
| Grover | 804 rounds for 1,048,576 answers, against 524,288 tries on average | calculated: ⌊π/4 · √N⌋, and N/2 |
| Noise | 94.9%, 81.7% and 74.9% found | the app: 1000 simulated shots, seed 1, noise model `fake_torino` or custom |
| Noise | T1 = 20 µs, T2 = 15 µs | the virtual qubit's settings, not a measured device |
| Noise | 40 drifting runs, average over 4000 | random phase steps, seed 7, sized to match T2 |
| Noise | T2 about 140 µs, 68 ns per two-qubit gate, 0.42% error, 134 steps | `fake_torino`, medians of a saved IBM snapshot: [note 4](../learning/04-noise-and-decoherence.md) |
| Error correction | Which check answers follow which flip; 0.6 and 0.8 survive | the simulator, five qubits |
| Error correction | 10% becomes 2.8%, 1% becomes 0.03%, 50% stays 50% | all eight flip patterns; assumes independent flips and perfect checks |
| Shor | Period 4, peaks at 0, 4, 8 and 12, factors 3 and 5 | the simulator, four qubits, 1000 shots, seed 1 |
| Shor | A fast quantum method, 1994 | [arXiv quant-ph/9508027](https://arxiv.org/abs/quant-ph/9508027), the full version of the 1994 paper |
| Shor | RSA-2048: under a million noisy qubits (2025), under 100,000 (2026) | estimates, not built machines: [arXiv 2505.15917](https://arxiv.org/abs/2505.15917), [arXiv 2602.11457](https://arxiv.org/abs/2602.11457) |
| Shor | Largest arrays hold about 10,000 qubits; long programs on them are an open challenge | [Google Quantum AI, March 2026](https://blog.google/innovation-and-ai/technology/research/neutral-atom-quantum-computers/), about neutral atoms |
| Shor | A standard for replacement keys since 2024 | [NIST FIPS 203](https://csrc.nist.gov/pubs/fips/203/final), August 2024 |

Simplified on purpose:

- **Noise**: the "86% untouched" counts only two-qubit gate errors.
- **Error correction**: the repository has no error-correction code beyond this small
  calculation. It is on the roadmap.
- **Shor**: the modular multiplication is written down as a table, not built from
  gates. Factoring 15 this way demonstrates the maths and is not a factoring program.

## How they are made

With the `narrated-video` skill from the owner's `claude_helper_setup` repository and
this project's [`video-quantum` skill](../../.claude/skills/video-quantum/SKILL.md),
which holds the scenes, the storyboards and the steps.
