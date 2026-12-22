# Control layer: requirements

Requirements for the simulated qubit-control signal chain (Phase 2 of the
[roadmap](../ROADMAP.md)). Each one has an ID. The code that implements it says
`Implements: <ID>` in a docstring, and each test that verifies it says
`Verifies: <ID>`. [`tools/traceability.py`](../../tools/traceability.py) turns
those tags and a test run into the [traceability matrix](traceability.md), and
CI fails if any requirement has no implementation, has no test, or has a test
that did not pass.

This is a simulation. "DAC" and "ADC" below are the number formats a real
RFSoC data converter would use; no hardware is involved.

## Conventions

- **Clock:** one sample per clock cycle, nominally 1 GS/s, so one cycle is 1 ns.
- **Q1.15:** 16-bit signed, value = code / 2¹⁵. **UQ0.16:** 16-bit unsigned,
  value = code / 2¹⁶.
- **Round half up:** to drop *k* low bits, add 2^(k−1) and shift right
  arithmetically. This is the only rounding rule in the bit-exact path.

## Fixed point

| ID | Requirement |
|---|---|
| CTL-FXP-001 | Wherever a value is shortened by *k* bits, it shall be rounded half up: `(x + 2^(k−1)) >> k` with an arithmetic shift. |
| CTL-FXP-002 | Where a rounded value can exceed its output width, it shall be saturated to the signed range of that width instead of wrapping. |

## Numerically controlled oscillator (NCO)

| ID | Requirement |
|---|---|
| CTL-NCO-001 | The output frequency shall be FTW × f_clk / 2³². For a requested frequency in [0, f_clk), the chosen FTW shall give a frequency within f_clk / 2³³ (half a step) of the request. |
| CTL-NCO-002 | The 32-bit phase accumulator shall hold `(start + k × FTW) mod 2³²` on cycle *k*, wrapping without error for every FTW from 0 to 2³² − 1. |
| CTL-NCO-003 | The sine table shall have 4096 entries of Q1.15, entry *a* = `rint(32767 × sin(2π a / 4096))`. |
| CTL-NCO-004 | The sine output shall be the table entry at the top 12 bits of the phase; the cosine output shall be the entry 1024 places (a quarter turn) further on, modulo 4096. |
| CTL-NCO-005 | A 32-bit phase offset shall be added to the accumulator, modulo 2³², before the top 12 bits are taken. |
| CTL-NCO-006 | Every output sample shall be within 32767 × 2π / 4096 + 0.5 (about 50.8) codes of 32767 × cos or sin of the exact, untruncated phase. |

## VHDL implementation

The hardware versions of the blocks above. Each is compared with its Python
model inside a simulator (GHDL, driven by cocotb). All of this is simulated:
nothing has been run on an FPGA.

| ID | Requirement |
|---|---|
| CTL-HDL-001 | The VHDL phase accumulator shall equal the golden model `nco.phases` bit for bit on every clock cycle, for edge-case tuning words (0, 1, half scale, all ones), random tuning words, and a run of 20,000 cycles. |
| CTL-HDL-002 | Reset shall be synchronous and active high: a rising edge with `rst = 1` shall set the phase to 0, and `rst` shall have no effect between rising edges. The first rising edge with `rst = 0` shall give 1 × FTW. |
| CTL-HDL-003 | A new tuning word shall take effect on the next rising edge and continue from the current phase, with no jump. |
| CTL-HDL-004 | The phase width shall be set by the generic `PHASE_BITS`. The design shall match the model at 32 bits (as used) and at 8 bits. |

## Pulse generator

| ID | Requirement |
|---|---|
| CTL-PLS-001 | The envelope ROM shall hold a lifted Gaussian (default 40 samples, σ = 10 samples) as UQ0.16 codes: `rint(value × 2¹⁶)`, capped at 65535. Its first and last samples shall be below 2% of full scale. |
| CTL-PLS-002 | Each output sample shall be `I = sat14(round(round(env × amp, 16) × cos, 18))` and `Q = sat14(round(round(env × amp, 16) × sin, 18))`, with `round` as in CTL-FXP-001, `sat14` as in CTL-FXP-002, and cos/sin from the NCO. |
| CTL-PLS-003 | With amplitude 0, every I and Q sample shall be 0. |
| CTL-PLS-004 | For every envelope code, amplitude code and phase, I and Q shall be valid 14-bit signed DAC codes, [−8192, 8191]. Saturation shall change a sample by at most 1 code. |
| CTL-PLS-005 | The area of the envelope (sum of the ROM codes / 2¹⁶, in samples) shall be within 0.1% of the area under the continuous lifted Gaussian. |
| CTL-PLS-006 | Every I and Q sample shall be within 14 codes of 8192 × env × amp × cos or sin of the exact phase, with env and amp the values of their codes. |

## Virtual qubit (plant model)

The qubit is simulated in floating point; these requirements pin down what the
model does, so the experiments built on it (C6) mean something. The defaults
(qubit IF 100 MHz, 50 MHz Rabi rate at full scale, T1 = 20 µs, T2 = 15 µs) are
illustrative, not measured on any device.

| ID | Requirement |
|---|---|
| CTL-QBT-001 | The qubit shall see each DAC sample *k* (absolute time since reset) as `c = (I + jQ) / 8192 × e^(−j2π f_q k / f_clk)` and turn its Bloch vector about the axis `(Re c, Im c, 0)` by `2π f_R |c| / f_clk`. Pulses shall use the free-running NCO phase at their start time. |
| CTL-QBT-002 | From \|0⟩, with no decoherence, an on-resonance pulse of envelope area *A* samples and amplitude *a* shall leave P(1) within 0.001 of sin²(θ/2), θ = 2π f_R a A / f_clk. |
| CTL-QBT-003 | A phase offset of 0 shall rotate about +X and an offset of 2³⁰ (90°) about +Y: a π/2 pulse from \|0⟩ shall end within 0.01 of (0, −1, 0) and (1, 0, 0) respectively. |
| CTL-QBT-004 | A square pulse detuned by Δ from the qubit shall leave P(1) within 0.001 of the generalized Rabi formula Ω²/(Ω² + Δ²) · sin²(√(Ω² + Δ²) t / 2). A π pulse at the wrong frequency (10 MHz off) shall leave P(1) below 0.9. |
| CTL-QBT-005 | With no drive for time τ, z shall relax as `1 − (1 − z) e^(−τ/T1)` and x, y shall shrink by `e^(−τ/T2)`; the same decay shall act during pulses. |
| CTL-QBT-006 | The model shall reject a non-positive T1, T2, Rabi rate or clock, a qubit frequency outside [0, f_clk), and T2 > 2 T1. |

## Readout

The resonator and ADC noise are a float model (the plant). The demodulator
and discriminator are bit-exact and will be built in VHDL in C5. Default
responses: 1000 codes at −30° (\|0⟩) and +30° (\|1⟩), noise 2000 codes per
sample, readout IF 50 MHz; illustrative values.

| ID | Requirement |
|---|---|
| CTL-RDO-001 | Each shot shall start in state 1 with probability P(1). Each ADC sample shall be `sat14(rint(Re(S × e^(jθ_k)) + n_k))`, with θ_k the readout NCO's exact phase, n_k Gaussian noise of the given standard deviation from a seeded generator, and S the state's response. A shot in state 1 shall switch to the state-0 response at a decay time drawn from an exponential distribution with mean T1. |
| CTL-RDO-002 | The demodulator shall compute `I = Σ x_k · cos_k` and `Q = −Σ x_k · sin_k` exactly, with cos and sin the readout NCO's Q1.15 outputs (CTL-NCO-004, CTL-NCO-005) and no rounding of products or sums. |
| CTL-RDO-003 | I and Q shall be held in 48-bit signed accumulators. Integration windows longer than 2¹⁸ samples shall be rejected, so the accumulators cannot overflow (\|sum\| ≤ 2¹⁸ × 8192 × 32767 < 2⁴⁷). |
| CTL-RDO-004 | The discriminator shall output 1 when I > threshold and 0 otherwise (I = threshold gives 0), with a 48-bit signed threshold. |
| CTL-RDO-005 | A readout NCO phase offset θ shall turn the demodulated (I, Q) point by −θ. Calibration shall choose θ so that the line from the state-0 to the state-1 centre lies along +I, and the threshold halfway between the two mean values of I. |
| CTL-RDO-006 | With noise and no decay, the measured assignment fidelity shall match `1 − Q(\|S₁ − S₀\| √(N/8) / σ)` within statistical error, and shall be 1 with no noise. With T1 decay, fidelity shall fall again for long windows. |

### Where the error bounds come from

- **CTL-PLS-004:** the largest product is 65534 × 32767 / 2¹⁸ = 8191.5 codes.
  Rounding half up makes it 8192, one more than 14 signed bits hold, so the
  output saturates to 8191. Without saturation it would wrap to −8192: a
  full-scale positive sample would become a full-scale negative one.

- **CTL-NCO-006:** the table is addressed with 12 of the 32 phase bits, so the
  phase used is up to one table step (2π / 4096 rad) behind the exact phase.
  A sine moves at most 1 per radian, so the sample is off by at most
  32767 × 2π / 4096 ≈ 50.3 codes, plus 0.5 for rounding the table entry.
- **CTL-PLS-006:** the same phase step costs 8192 × 2π / 4096 ≈ 12.6 DAC codes.
  The roundings add at most 0.06 + 0.06 + 0.13 + 0.5 codes, and the table's
  peak of 32767 instead of 32768 adds 0.25: about 13.6 in total.
- **CTL-RDO-006:** an ADC sample `x_k = Re(S e^(jθ_k)) + n_k`, times
  `cos θ_k`, has mean `Re(S) / 2` and noise variance `σ² / 2` (both times the
  NCO scale). Over *N* samples the two centres are `|S₁ − S₀| N / 2` apart and
  the noise is `σ √(N/2)`. A shot is misread when the noise goes past half the
  gap: `Q(|S₁ − S₀| N / 4 / (σ √(N/2))) = Q(|S₁ − S₀| √(N/8) / σ)`.
