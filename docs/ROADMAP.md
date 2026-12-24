# Roadmap

Decoherence Lab grows in phases. Each step is one small pull request with
tests and a plain-language [learning note](learning/README.md). Everything is
**simulated** unless a step says otherwise.

**Status labels** say what is on the `main` branch, not what is hoped for:

| Label | Meaning |
|---|---|
| ✅ done | Merged. You can run it today. |
| 🔨 in progress | Some steps are merged, others are not. |
| planned | Nothing is built yet. |

## How the phases fit together

A **qubit** is the quantum version of a bit. Building and running one takes
several layers of engineering, and each phase here covers one of them:

```mermaid
flowchart TD
    control["<b>Control layer</b> (phase 2)<br/>makes the radio pulses"]
    chip["<b>Chip design</b> (phase 5)<br/>the shapes on the chip"]
    qubit["<b>Virtual qubit</b> (phase 2)<br/>a simulated qubit"]
    readout["<b>Readout</b> (phase 2)<br/>turns the returning signal into a bit"]
    decoder["<b>Decoder</b> (phase 3)<br/>works out which errors happened"]
    cal["<b>Calibration</b> (phase 4)<br/>keeps the settings right"]

    control -- "pulses at that frequency" --> qubit
    chip -. "sets the qubit's frequency" .-> qubit
    qubit -- "returning signal" --> readout
    readout -. "measured bits" .-> decoder
    decoder -. "corrections" .-> control
    readout -. "measured bits" .-> cal
    cal -. "updated frequency and pulse size" .-> control

    classDef progress fill:#dbeafe,stroke:#257de0,color:#191919
    classDef planned fill:#f5f5f5,stroke:#8a8a8a,color:#191919,stroke-dasharray:5 4
    class control,qubit,readout progress
    class chip,decoder,cal planned
```

*Blue boxes are in progress, dashed grey boxes are planned. Dotted arrows are
connections that do not exist in this repository yet.*

In words: the shapes on the chip set the frequency a qubit responds to. The
control layer sends pulses at that frequency, and the qubit's state changes.
Readout sends a second tone and turns what comes back into a 0 or a 1. The
decoder looks at many of those bits, from many qubits, and works out which
errors happened. It cannot fix a single bit on its own.

For what companies use at each layer, see
[the industry toolchain](industry-toolchain.md).

Phase 1 is not in the picture. It works one level up, where a program is a
list of ideal operations and the pulses are hidden.

## Phases

| Phase | Theme | Status |
|---|---|---|
| 1 | [Algorithms and noise](#phase-1-algorithms-and-noise) | ✅ done (no real-hardware run recorded yet) |
| 1, side track | [Rust simulator core](#performance-track-rust-simulator-core) | planned |
| 2 | [Control layer](#phase-2-control-layer) | 🔨 in progress |
| 3 | [Error correction and decoder](#phase-3-error-correction-and-decoder) | planned |
| 4 | [Calibration and operations](#phase-4-calibration-and-operations) | planned |
| 5 | [Chip design](#phase-5-chip-design) | planned |
| 6 | [Real control hardware](#phase-6-real-control-hardware-optional) (optional) | planned |

## Phase 1: Algorithms and noise

Write a quantum circuit simulator by hand, check it against Qiskit, then see
how errors change the answer. The example program is **Grover's search**, which
finds a marked item in fewer steps than checking the items one by one.

| Step | Contents | Status | Pull request |
|---|---|---|---|
| MR&nbsp;1 | Scaffold: packaging, lint, type-check, tests, CI | ✅ done | [#1](https://github.com/bjl14710/Decoherence_Lab/pull/1) |
| MR&nbsp;2 | From-scratch state-vector simulator (NumPy only) | ✅ done | [#2](https://github.com/bjl14710/Decoherence_Lab/pull/2) |
| MR&nbsp;3 | Grover's search, 2–4 qubits, with a step-by-step amplitude trace | ✅ done | [#3](https://github.com/bjl14710/Decoherence_Lab/pull/3) |
| MR&nbsp;4 | Plots and an interactive Streamlit app | ✅ done | [#4](https://github.com/bjl14710/Decoherence_Lab/pull/4) |
| MR&nbsp;5 | Ideal against noisy, with Qiskit Aer noise models | ✅ done | [#5](https://github.com/bjl14710/Decoherence_Lab/pull/5) |
| MR&nbsp;6 | Real IBM hardware runner: dry run by default, results saved as evidence | ✅ done (no real run recorded yet) | [#6](https://github.com/bjl14710/Decoherence_Lab/pull/6) |
| MR&nbsp;7 | Demo video, screenshots and a proof page | ✅ done | [#7](https://github.com/bjl14710/Decoherence_Lab/pull/7) |
| MR&nbsp;8 | Project configuration for Claude Code | ✅ done | [#8](https://github.com/bjl14710/Decoherence_Lab/pull/8) |

#2–#8 were stacked on each other and reached `main` together in
[#9](https://github.com/bjl14710/Decoherence_Lab/pull/9).

### Performance track: Rust simulator core

**Status: planned.** There is no Rust code in this repository.

The idea is to rewrite the simulator's inner loop in Rust and check it against
the NumPy version, which stays as the reference. The reason is size: the
simulator stores one complex number per possible outcome, so every extra qubit
doubles the memory and the work. Speedups will be quoted only once they are
measured.

## Phase 2: Control layer

A gate on a superconducting qubit is a short radio pulse. This phase builds the
electronics that make those pulses and read the answer: the parts written for
an FPGA in **VHDL** (a hardware description language), and the qubit itself
as a Python model. Nothing has been run on an FPGA or a real qubit.

```text
[Python sequencer] → [VHDL NCO/DDS] → [VHDL pulse generator: envelope × carrier → I/Q DAC samples]
        → [Python virtual qubit + readout resonator model]
        → [VHDL readout demodulator: ADC samples × NCO → integrate → I/Q point → threshold → bit]
        → [Python: histograms, IQ-blob plots, Rabi/T1 experiments, GUI]
```

The terms are explained in learning notes
[6](learning/06-a-qubit-gate-is-a-radio-pulse.md) (NCO, I/Q, pulses) and
[7](learning/07-the-virtual-qubit-and-readout.md) (Rabi, T1, readout).

Requirements: [`docs/control/requirements.md`](control/requirements.md).
Traceability: [`docs/control/traceability.md`](control/traceability.md).

| Step | Contents | Status | Pull request |
|---|---|---|---|
| C1a | Bit-exact Python models of the NCO and pulse generator; requirements and traceability check in CI | ✅ done | [#10](https://github.com/bjl14710/Decoherence_Lab/pull/10), landed in [#12](https://github.com/bjl14710/Decoherence_Lab/pull/12) |
| C1b | Virtual qubit (Rabi, T1, T2) and dispersive readout models; IQ-blob and readout-fidelity plots | ✅ done | [#11](https://github.com/bjl14710/Decoherence_Lab/pull/11), landed in [#12](https://github.com/bjl14710/Decoherence_Lab/pull/12) |
| C2 | HDL toolchain (GHDL + cocotb) and the VHDL phase accumulator | ✅ done | [#13](https://github.com/bjl14710/Decoherence_Lab/pull/13) |
| C3 | VHDL NCO/DDS with spectral and coverage checks | planned (next) | |
| C4 | VHDL pulse generator and minimal sequencer | planned | |
| C5 | VHDL readout demodulator and discriminator, with measured latency | planned | |
| C6a | Closed loop with the virtual qubit; Rabi sweep and automatic π-pulse calibration | planned | |
| C6b | T1 experiment, and both experiments in the GUI | planned | |

### Later (not planned in detail)

- Active reset and feedback: measure, then a conditional pulse, with latency counted in cycles
- Frequency-multiplexed readout of several virtual qubits on one line
- A parallel NCO (several samples per clock), as real RFSoC designs need
- DRAG pulses

## Phase 3: Error correction and decoder

**Status: planned.**

Qubits make errors far more often than ordinary bits. **Error correction**
spreads one protected (*logical*) qubit over many physical ones and measures
them again and again for signs of trouble. A **decoder** is the classical
program that turns those signs into "this is the error that most likely
happened".

- Start with a repetition code, the simplest error-correcting code, then a small
  **surface code** (qubits on a 2D grid). Simulate both with
  [Stim](https://github.com/quantumlib/Stim), a fast simulator for
  error-correction circuits.
- Decode with [PyMatching](https://pymatching.readthedocs.io/), and use
  [sinter](https://github.com/quantumlib/Stim/tree/main/glue/sample) to run many
  shots. The goal is the **threshold**: the physical error rate below which
  adding qubits helps instead of hurting.
- Repeat the study in Riverlane's
  [Deltakit](https://github.com/Deltakit/deltakit), a toolkit for
  error-correction experiments.
- Stretch goal: a [Union-Find](https://arxiv.org/abs/1709.06218) decoder in VHDL,
  first for a distance-3 repetition code, checked against PyMatching, with
  notes on decoding fast enough to keep up with the qubits.

## Phase 4: Calibration and operations

**Status: planned.**

A qubit's best settings drift, so real systems re-measure and correct them
regularly. That is **calibration**.

- Virtual qubits whose settings drift over time, with automatic re-calibration
  (readout, then pulse size, then frequency)
- A scheduler that knows which calibration depends on which, and re-runs only
  what is needed
- A monitoring dashboard for a virtual "fleet" of qubits, in the style of
  [Grafana](https://grafana.com/)

## Phase 5: Chip design

**Status: planned.** A side quest, to see where a qubit's frequency comes from.

- Lay out a 2-qubit chip in
  [Quantum Metal](https://github.com/qiskit-community/qiskit-metal), export it as
  GDS (the standard file format for chip layouts) and open it in
  [KLayout](https://www.klayout.de/).
- Calculate the frequency of a **transmon**, a common kind of superconducting
  qubit, with [scqubits](https://scqubits.readthedocs.io/en/latest/guide/qubits/transmon.html).
- Optional: simulate the layout's electromagnetic fields with
  [Palace](https://awslabs.github.io/palace/stable/), an open-source solver from
  AWS.

> **Name change.** Quantum Metal used to be called Qiskit Metal. It started at
> IBM and is now [a community project](https://github.com/qiskit-community/qiskit-metal#readme),
> developed through the [Quantum Device Consortium](https://qdc-qcsa.vercel.app).
> The rename is only partly done. As of version 0.10.2 (checked 2026-12-22) you
> install [`quantum-metal`](https://pypi.org/project/quantum-metal/) but still
> write `import qiskit_metal`.

## Phase 6: Real control hardware (optional)

**Status: planned.** It needs a board, so it may never happen.

Port the control layer to an RFSoC 4x2 board with
[QICK](https://docs.qick.dev/), an open-source qubit controller. An **RFSoC** is
an FPGA with fast radio-frequency converters on the same chip. This would test
the electronics, not a qubit: a qubit also needs a chip and a cryogenic fridge.
