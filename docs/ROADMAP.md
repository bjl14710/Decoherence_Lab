# Roadmap

Decoherence Lab grows in phases. Each step is one small pull request with
tests and a plain-language [learning note](learning/README.md). Everything is
simulated unless a step says otherwise.

| Phase | Theme | Steps | Status |
|---|---|---|---|
| 1 | Algorithms and noise | From-scratch simulator, Grover's search, GUI, noise models, real IBM hardware runner (MR 1–6) | ✅ done (no real-hardware run recorded yet) |
| 2 | Control layer | VHDL NCO, pulse generator, readout demodulator, virtual-qubit hardware-in-the-loop, Rabi and T1 calibration (C1–C6) | 🔨 in progress |
| 3 | Error correction | Stim + PyMatching surface-code threshold study with sinter; reproduce in Riverlane's Deltakit. Stretch: a Union-Find decoder in VHDL checked against PyMatching | planned |
| 4 | Calibration and operations | Drifting qubits, a dependency-graph calibration scheduler, Grafana-style monitoring of a virtual "fleet" | planned |
| 5 | Chip design side quest | A 2-qubit layout in Qiskit Metal → GDS in KLayout; transmon frequencies with scqubits; optional EM simulation with AWS Palace | planned |
| 6 | Real hardware (optional) | QICK on an RFSoC 4x2 board | planned |

## Phase 2: control layer

```text
[Python sequencer] → [VHDL NCO/DDS] → [VHDL pulse generator: envelope × carrier → I/Q DAC samples]
        → [Python virtual qubit + readout resonator model]
        → [VHDL readout demodulator: ADC samples × NCO → integrate → I/Q point → threshold → bit]
        → [Python: histograms, IQ-blob plots, Rabi/T1 experiments, GUI]
```

Requirements: [`docs/control/requirements.md`](control/requirements.md).
Traceability: [`docs/control/traceability.md`](control/traceability.md).

| Step | Contents | Status |
|---|---|---|
| C1a | Bit-exact Python models of the NCO and pulse generator; requirements and traceability check in CI | ✅ done |
| C1b | Virtual qubit (Rabi, T1, T2) and dispersive readout models; IQ-blob and readout-fidelity plots | ✅ done |
| C2 | HDL toolchain (GHDL + cocotb) and the VHDL phase accumulator | 🔨 in review |
| C3 | VHDL NCO/DDS with spectral and coverage checks | next |
| C4 | VHDL pulse generator and minimal sequencer | |
| C5 | VHDL readout demodulator and discriminator, with measured latency | |
| C6a | Closed loop with the virtual qubit; Rabi sweep and automatic π-pulse calibration | |
| C6b | T1 experiment, and both experiments in the GUI | |

### Later (not planned in detail)

- Active reset and feedback: measure, then a conditional pulse, with latency counted in cycles
- Frequency-multiplexed readout of several virtual qubits on one line
- A drifting virtual qubit with automatic re-calibration (readout → Rabi → Ramsey)
- A parallel NCO (several samples per clock), as real RFSoC designs need
- DRAG pulses
- Port to real hardware with QICK on an RFSoC 4x2 board
- A hardware Union-Find decoder for a distance-3 repetition code, checked against PyMatching
