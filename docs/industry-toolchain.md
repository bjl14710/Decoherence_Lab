# What the industry uses, layer by layer

Building a quantum computer takes many kinds of engineering. This page walks
through the layers, from the chip to the compiler. For each one: what it does,
which tools people use, and what this repository uses instead and why.

It is written for an engineer who is new to quantum. It is a map, not a
buyer's guide: a tool is listed because a linked source describes it, not
because it is the best one.

> Facts and links checked on **2026-12-23**. Company names and products change
> quickly. "This repository" means what is merged; planned work is marked
> *planned*, and the [roadmap](ROADMAP.md) has the details.

## The short version

A **qubit** is the quantum version of a bit. Several kinds exist. This project
follows **superconducting** qubits: circuits on a chip, kept very cold and
driven by radio pulses. **Trapped-ion** and **neutral-atom** qubits are single
atoms, held in place and driven mostly by lasers.

| Layer | What it answers | Industry examples | This repository |
|---|---|---|---|
| [1. Chip layout](#1-chip-layout) | What shapes go on the chip? | Quantum Metal, KQCircuits, gdsfactory, KLayout | *planned* |
| [2. Electromagnetic simulation](#2-electromagnetic-simulation) | How will those shapes behave? | Ansys HFSS and Q3D, COMSOL, Sonnet, Palace, Elmer | *planned* |
| [3. Qubit physics](#3-qubit-physics) | What frequency, and how long does it last? | scqubits, QuTiP, pyEPR | A small hand-written qubit model |
| [4. Mechanics and optics](#4-mechanics-and-optics) | What holds it, and how does light reach it? | Ansys Zemax OpticStudio | Nothing, not planned |
| [5. Fabrication](#5-fabrication) | Who makes the chip? | imec, GlobalFoundries, Anderon | Nothing, not planned |
| [6. Control electronics](#6-control-electronics) | What sends the pulses and reads the answer? | Quantum Machines, Qblox, Zurich Instruments, Keysight, QICK, QubiC, ARTIQ | Python models and VHDL, simulated |
| [7. Error correction](#7-error-correction) | Which errors just happened? | Stim, PyMatching, Deltakit, Riverlane's and Google's decoders | *planned* |
| [8. Compilers and performance](#8-compilers-and-performance) | How does a program become pulses, fast enough? | Qiskit, TKET, Guppy, CUDA-Q | A NumPy simulator, checked against Qiskit |

## 1. Chip layout

**What it does.** Draws the metal shapes on the chip. The result is a **GDS**
file, the layout format chip factories accept. Most tools here are Python
libraries: you write code that places a qubit, instead of drawing it.

**What people use**

- [Quantum Metal](https://github.com/qiskit-community/qiskit-metal) (formerly
  Qiskit Metal): a library of qubit shapes, with exports to GDS and to
  simulators.
- [KQCircuits](https://iqm-finland.github.io/KQCircuits/): made by the quantum
  computer company IQM, built on KLayout.
- [gdsfactory](https://github.com/gdsfactory/gdsfactory): general chip layout,
  from photonics to quantum. [QPDK](https://gdsfactory.github.io/quantum-rf-pdk/)
  adds superconducting parts to it.
- [KLayout](https://www.klayout.de/): the viewer and editor for the finished
  file. It also runs [design-rule checks](https://www.klayout.de/doc/manual/drc.html).

**This repository.** Nothing yet. Phase 5 plans a one-qubit layout with
Quantum Metal and KLayout, because both are free and scripted in Python.

## 2. Electromagnetic simulation

**What it does.** Predicts how the shapes behave at microwave frequencies
before anyone pays to make them: which frequencies they resonate at, and how
strongly neighbours affect each other. If you have simulated an antenna or a
PCB trace, it is the same job.

**What people use**

- Commercial:
  [Ansys HFSS](https://ansys.synopsys.com/products/electronics/ansys-hfss) for
  full 3D fields and
  [Ansys Q3D](https://ansys.synopsys.com/products/electronics/ansys-q3d-extractor)
  for resistance, inductance and capacitance. Ansys is now part of Synopsys.
  COMSOL and Ansys are the references that
  [one 2025 paper](https://arxiv.org/abs/2511.01220) checks an open-source
  superconducting-circuit workflow against.
- [Sonnet](https://www.sonnetsoftware.com/products/sonnet-suites/), for flat
  layered circuits. [This paper](https://arxiv.org/abs/1802.00633) uses it to
  get a qubit's capacitances.
- Open source: [Palace](https://awslabs.github.io/palace/stable/), released by
  the
  [AWS Center for Quantum Computing](https://aws.amazon.com/blogs/quantum-computing/aws-releases-open-source-software-palace-for-cloud-based-electromagnetics-simulations-of-quantum-computing-hardware/),
  and [Elmer](https://research.csc.fi/service/elmer/), a general solver that
  Quantum Metal has a
  [qubit tutorial](https://qiskit-community.github.io/qiskit-metal/tut/4-Analysis/4.19-Analyze-a-transmon-using-ElmerFEM.html)
  for.

**This repository.** Nothing yet. Phase 5 plans to simulate the layout's
capacitance with Palace or Elmer, because both are open source.

## 3. Qubit physics

**What it does.** Turns circuit values (capacitance, inductance) into qubit
properties: its frequency, and how long it keeps its state.

**What people use**

- [scqubits](https://scqubits.readthedocs.io/en/latest/): energy levels and
  coherence times of superconducting qubits. **Coherence time** is how long a
  qubit stays usable.
- [QuTiP](https://qutip.org/): simulates any small quantum system over time,
  including its losses.
- [pyEPR](https://github.com/zlatko-minev/pyEPR): the bridge from layer 2. It
  turns an electromagnetic simulation into qubit properties.

**This repository.** A small hand-written model,
[`qubit.py`](../src/decoherence_lab/control/qubit.py). It takes the frequency
and lifetimes as inputs instead of calculating them, because its job is to
react to pulses sample by sample. [Note 7](learning/07-the-virtual-qubit-and-readout.md)
explains it. scqubits is *planned* for phase 5.

## 4. Mechanics and optics

**What it does.** Superconducting chips need a housing inside a very cold
refrigerator. Trapped ions and neutral atoms need lenses that focus a separate
laser spot on each atom.

**What people use**

- [Ansys Zemax OpticStudio](https://ansys.synopsys.com/products/optics/ansys-zemax-opticstudio)
  traces light through lenses. Published examples:
  [laser spots for single trapped ions](https://arxiv.org/abs/2402.13560) and
  [an imaging lens for trapped ions and atoms](https://arxiv.org/abs/2507.15786).
- CODE V does the same kind of job. It
  [moved from Synopsys to Keysight](https://www.nafems.org/about-us/media/news/industrynews1003/keysight-completes-acquisition-of-synopsys-optical-solutions-group-and-ansys-powerartist/).
- Housings are a job for ordinary mechanical CAD, such as
  [SOLIDWORKS](https://www.3ds.com/products/solidworks).

We found no public source naming a quantum company that uses CODE V or
SOLIDWORKS, so this page does not claim one.

**This repository.** Nothing, and nothing planned. The project is about signals
and software.

## 5. Fabrication

**What it does.** Makes the chip. A factory (**foundry**) publishes a **PDK**, a
process design kit: the layers it offers and the rules a layout must obey.
**DRC**, a design-rule check, tests the layout against those rules. Then the
layout becomes masks, and the masks print wafers. Mainstream factories use
300 mm wafers, so making qubits on them means using mature equipment.

**Who does it**

- **imec** has published
  [superconducting qubits made on 300 mm wafers](https://www.nature.com/articles/s41586-024-07941-9).
  Silicon spin qubits, a different kind that resembles a transistor, have also
  been [made in a 300 mm foundry](https://www.nature.com/articles/s41586-025-09531-9),
  with the company Diraq.
- **GlobalFoundries**
  [says it is developing](https://www.photonicsonline.com/doc/globalfoundries-launches-quantum-technology-solutions-to-scale-u-s-quantum-manufacturing-0001)
  processes for several kinds of qubit. Its existing FDX process already makes
  control and readout chips that work in the cold.
- **Anderon**, an IBM company,
  [offers superconducting-qubit wafers](https://newsroom.ibm.com/2026-09-16-anderon,-an-ibm-company,-finalizes-agreement-with-the-u-s-department-of-commerce-for-a-1-billion-chips-award-to-accelerate-r-d-for-u-s-based-pure-play-quantum-foundry)
  from a 300 mm factory.

**This repository.** Nothing, and nothing planned. Phase 5 stops at a layout
file that is never sent to a factory.

## 6. Control electronics

**What it does.** Makes the pulses that change a qubit, and turns the signal
that comes back into a 0 or a 1. This is the layer this project spends most of
its time on, and the closest to radio work.

**What people use**

| System | From | What the source says |
|---|---|---|
| [OPX1000](https://docs.quantum-machines.co/latest/) | Quantum Machines | Its pulse processors are [FPGA-based](https://www.amd.com/content/dam/amd/en/documents/resources/case-studies/quantum-machines-case-study.pdf) |
| [Cluster modules](https://docs.qblox.com/en/main/products/architecture/sequencers/sequencer.html) | Qblox | Each sequencer is a processor inside the FPGA, with its own assembly language |
| [ZQCS](https://www.zhinst.com/en/news/zurich-instruments-launches-zqcs-quantum-control-system-master-long-lived-logical-qubit/) | Zurich Instruments | Launched March 2026. The earlier QCCS uses [RFSoC chips](https://www.amd.com/content/dam/amd/en/documents/resources/case-studies/zurich-instruments-case-study.pdf) |
| [Quantum Control System](https://www.keysight.com/zz/en/assets/3122-1763/flyers/Quantum-Control-System.pdf) | Keysight | Built from plug-in PXIe modules |
| [QICK](https://docs.qick.dev/) | Open source | Runs on ready-made RFSoC boards ([paper](https://arxiv.org/abs/2110.00557)) |
| [QubiC](https://arxiv.org/abs/2309.10333) | Open source | For superconducting qubits; version 2.0 runs on an RFSoC board |
| [ARTIQ](https://m-labs.hk/artiq/artiq/) with [Sinara](https://m-labs.hk/artiq/sinara-core/) hardware | M-Labs and others | Python-like programs run on an FPGA with nanosecond timing |

An **RFSoC** is an FPGA with fast radio converters
[on the same chip](https://www.amd.com/en/products/adaptive-socs-and-fpgas/soc/zynq-ultrascale-plus-rfsoc.html).

**This repository.** Python models of the oscillator, pulse generator and
readout ([`control/`](../src/decoherence_lab/control/)), and the first
matching block in VHDL ([`hdl/`](../hdl/README.md)), simulated with
[GHDL](https://ghdl.github.io/ghdl/) and [cocotb](https://docs.cocotb.org/en/stable/).
Writing it by hand is the point: the products above hide exactly the parts
worth learning. **Nothing here has run on an FPGA or driven a real qubit.** A
port to QICK is *planned, optional* (phase 6).

## 7. Error correction

**What it does.** Spreads one protected qubit over many real ones and measures
them again and again. A **decoder** reads those measurements and works out the
most likely error. It has to keep up: if results arrive faster than it can
decode them, the backlog grows.

**What people use**

- [Stim](https://github.com/quantumlib/Stim): a
  [fast simulator](https://quantum-journal.org/papers/q-2021-07-06-497/) for
  error-correction circuits.
- [PyMatching](https://pymatching.readthedocs.io/en/stable/): a decoder that
  finds the most probable set of errors by matching up the warning signs.
- [Deltakit](https://github.com/Deltakit/deltakit): Riverlane's Python toolkit
  for designing and running error-correction experiments.
- Riverlane's hardware decoder runs in an FPGA. On one of
  Rigetti's superconducting processors it had a
  [response time of 9.6 µs for 9 rounds of measurement](https://arxiv.org/abs/2410.05202). The product is called
  [Deltaflow](https://www.riverlane.com/deltaflow).
- Google's [Willow experiment](https://arxiv.org/abs/2408.13687) decoded in real
  time with **software on a workstation**: 63 µs on average, with a new round
  every 1.1 µs. That was the distance-5 code; the larger distance-7 code was a
  separate result. **Distance** is the smallest number of errors that can fool
  the code, so larger is better.

The two times come from different experiments, so they are not a race result.

**This repository.** Nothing yet. Phase 3 plans to use Stim and PyMatching,
then a small decoder in VHDL whose error rate is compared with PyMatching's.
Deltakit may come later.

## 8. Compilers and performance

**What it does.** Rewrites a program into the few operations and connections a
device really has (**transpiling**), using as few error-prone steps as possible.

**What people use**

- [Qiskit](https://github.com/Qiskit/qiskit): IBM's toolkit. You use it from
  Python, but its internal data model is
  [written in Rust](https://github.com/Qiskit/qiskit/blob/main/README.md), and a
  [C interface](https://quantum.cloud.ibm.com/docs/en/api/qiskit-c) gives other
  languages access to it.
- [TKET](https://github.com/quantinuum/tket): Quantinuum's compiler, written in
  C++ and used from Python as `pytket`.
- [Guppy](https://docs.quantinuum.com/guppy/): Quantinuum's language embedded in
  Python, for programs that react to measurements as they run.
- [CUDA-Q](https://nvidia.github.io/cuda-quantum/latest/): NVIDIA's platform
  for programs that mix ordinary and quantum processors, in C++ and Python.

The pattern is the same in most of them: Python on the outside, a fast compiled
language on the inside.

**This repository.** A
[simulator written from scratch in NumPy](../src/decoherence_lab/statevector.py),
so that every step of the math can be read. Qiskit checks its answers,
transpiles circuits and models the noise. A Rust core is *planned*; there is no
Rust code today.

## Is this just SDR?

**SDR** is software-defined radio: digitise the signal early, do the rest in
code. If you know it, you already know most of the signal path in layer 6.

| In a radio | In qubit control | In this repository |
|---|---|---|
| NCO: a digital oscillator | Sets the pulse frequency | [`nco.py`](../src/decoherence_lab/control/nco.py), [`phase_accumulator.vhd`](../hdl/rtl/phase_accumulator.vhd) |
| Mix a baseband signal onto a carrier | Shape a pulse and move it to the qubit's frequency | [`pulse.py`](../src/decoherence_lab/control/pulse.py) |
| I/Q demodulation, then integrate | Read the qubit from the returning tone | `demodulate` in [`readout.py`](../src/decoherence_lab/control/readout.py) |
| Decide which symbol was sent | Decide 0 or 1 | `discriminate` in the same file |

This is how real systems work too. The [QICK paper](https://arxiv.org/abs/2110.00557)
describes digital up- and down-conversion with NCOs, and Quantum Machines
documents its
[fixed-point demodulation](https://docs.quantum-machines.co/latest/docs/Guides/demod/).

**So what is different?**

1. **Where the maths runs.** GNU Radio processes blocks of samples on a PC. Here
   the maths is wired into FPGA logic.
2. **Timing is fixed, not just fast.** A radio can buffer and catch up. A qubit
   loses its state while it waits, and its phase keeps turning, so each pulse
   must start on an exact clock cycle. In this project's models a pulse is 40 samples and a readout 400,
   which is 40 ns and 400 ns at the nominal 1 GS/s.
3. **Phase is the instruction.** In a radio, a phase error is something to track
   and remove. Here, the phase of the pulse selects which operation the qubit
   performs.
4. **The channel answers back.** Measuring a qubit changes it, so you cannot
   listen again to the same signal. You repeat the whole experiment instead.

So: the same building blocks, under stricter timing, attached to a very odd
antenna.

## Words used here

- **Coherence time:** how long a qubit keeps its state well enough to use.
- **Decoder:** the program or circuit that works out which errors happened.
- **DRC:** design-rule check, the automatic test of a layout before fabrication.
- **FPGA:** a chip whose logic you configure yourself.
- **Foundry:** a company that makes chips from other people's designs.
- **GDS:** the standard file format for chip layouts.
- **I/Q:** the two parts of a radio signal that together give its size and phase.
- **NCO:** numerically controlled oscillator, a digital sine-wave source.
- **PDK:** process design kit, a foundry's layers, parts and rules.
- **RFSoC:** an FPGA with fast radio converters on the same chip.
- **Transpile:** rewrite a circuit using only what a given device can do.
