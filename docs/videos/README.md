# Narrated videos

Short videos that explain the ideas behind this project. The voice is generated on
the computer that made them, and every scene is drawn by code. Each has a caption
file (`.srt`) next to it.

| Video | What it covers | Length | Made |
|---|---|---|---|
| [The math inside a quantum computer](quantum-math.mp4) | Amplitudes and chances, a gate as a matrix, interference, entanglement, then all four in Grover's search | 5:10 | 2026-12-23 |
| [How FPGAs are used in quantum computers](fpga-control.mp4) | What an FPGA is, why timing matters, making a pulse, reading a qubit, reacting, error correction, and where FPGAs stop | 4:56 | 2026-12-23 |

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
and negative ones, and says so at the end.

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

## How they are made

With the `narrated-video` skill from the owner's `claude_helper_setup` repository and
this project's [`video-quantum` skill](../../.claude/skills/video-quantum/SKILL.md),
which holds the scenes, the storyboards and the steps.
