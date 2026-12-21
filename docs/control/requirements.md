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

## Pulse generator

| ID | Requirement |
|---|---|
| CTL-PLS-001 | The envelope ROM shall hold a lifted Gaussian (default 40 samples, σ = 10 samples) as UQ0.16 codes: `rint(value × 2¹⁶)`, capped at 65535. Its first and last samples shall be below 2% of full scale. |
| CTL-PLS-002 | Each output sample shall be `I = sat14(round(round(env × amp, 16) × cos, 18))` and `Q = sat14(round(round(env × amp, 16) × sin, 18))`, with `round` as in CTL-FXP-001, `sat14` as in CTL-FXP-002, and cos/sin from the NCO. |
| CTL-PLS-003 | With amplitude 0, every I and Q sample shall be 0. |
| CTL-PLS-004 | For every envelope code, amplitude code and phase, I and Q shall be valid 14-bit signed DAC codes, [−8192, 8191]. Saturation shall change a sample by at most 1 code. |
| CTL-PLS-005 | The area of the envelope (sum of the ROM codes / 2¹⁶, in samples) shall be within 0.1% of the area under the continuous lifted Gaussian. |
| CTL-PLS-006 | Every I and Q sample shall be within 14 codes of 8192 × env × amp × cos or sin of the exact phase, with env and amp the values of their codes. |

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
