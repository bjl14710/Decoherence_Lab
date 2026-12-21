# A qubit gate is a radio pulse

*Phase 2, step C1a. Written for an RF or FPGA engineer who is new to qubits.
All numbers below come from running the models in
[`src/decoherence_lab/control/`](../../src/decoherence_lab/control/); see
"Check it yourself" at the end. This is a simulation: no hardware is involved.*

## The idea in one paragraph

In Phase 1 a gate was a matrix. On a superconducting quantum computer, the
same gate is a **microwave pulse** a few tens of nanoseconds long, sent down a
cable to the chip at the qubit's own frequency (typically 4–6 GHz). How much
the qubit rotates depends on the pulse's **area** (strength × time); which axis
it rotates around depends on the pulse's **phase**. Making those pulses, on
time and with the right phase, is the job of FPGA control electronics. If you
have built a software-defined radio transmitter, you have built most of it.

## The signal chain this phase builds

```text
sequencer → NCO → pulse generator → DAC codes (I, Q) → [mixer to GHz: not modelled]
```

The FPGA works at an **intermediate frequency** (IF) of tens to hundreds of
MHz. An IQ mixer, or the RFSoC's own digital up-converter, shifts that to the
qubit frequency. These models stop at the DAC codes, and use one sample per
clock at a nominal 1 GS/s, so **one clock cycle is 1 ns**.

## 1. The NCO: a sine wave from a counter

An NCO (numerically controlled oscillator, the core of a DDS) is a 32-bit
**phase accumulator**: every clock cycle it adds the **frequency tuning word**
(FTW) and wraps around at 2³², which stands for one full turn.

```text
output frequency = FTW × f_clk / 2³²
```

**Worked example.** For 100 MHz at 1 GS/s, FTW = 0.1 × 2³² = 429,496,729.6,
which rounds to **429,496,730**. That gives 100,000,000.093 Hz: the error is
under half of one step, and a step is 10⁹ / 2³² = **0.23 Hz**.

The first four accumulator values are 0, 429,496,730, 858,993,460 and
1,288,490,190: each is a tenth of a turn more than the last.

### The lookup table

The top **12** bits of the phase address a table of 4096 sine values in Q1.15
(16-bit signed, peak ±32767). The four phases above give addresses 0, 409, 819
and 1228. The cosine output reads the same table 1024 places further on: a
quarter turn.

| Sample | Address | cos (table) | cos (exact) | sin (table) | sin (exact) |
|---|---|---|---|---|---|
| 0 | 0 | 32767 | 32767.00 | 0 | 0.00 |
| 1 | 409 | 26527 | 26509.06 | 19236 | 19259.96 |
| 2 | 819 | 10135 | 10125.56 | 31160 | 31163.27 |
| 3 | 1228 | −10087 | −10125.56 | 31176 | 31163.27 |

The table values are off by up to a few tens of codes. That is **phase
truncation**: the 20 bits below the address are ignored, so the phase used can
be up to one table step (2π / 4096 rad) behind the exact phase. A sine changes
by at most 1 per radian, so the error is at most 32767 × 2π / 4096 + 0.5 ≈ **50.8
codes** (requirement CTL-NCO-006). Over 100,000 samples at 100 MHz the largest
error measured was **40.4 codes**. In the spectrum this error shows up as
spurs; C3 will measure them.

> **SDR mapping:** this is exactly the NCO in a GNU Radio signal source or a
> Xilinx DDS Compiler. The "spur-free dynamic range" you know from those is
> what the truncation sets here.

### Phase offset

A second 32-bit word is added to the phase just before the table. An offset of
2³⁰ (a quarter turn) turns the cosine output into minus the sine:
`0, −19236, −31160, −31176`. Real control systems use this to change a
pulse's phase without touching the accumulator, which matters for the qubit
(see "Why the NCO never resets" below).

## 2. I and Q: one complex signal on two wires

The pulse generator outputs two sample streams, **I** and **Q**, which
together carry one complex signal `A[k] · e^{jφ[k]}`:

```text
I[k] = A[k] · cos φ[k]        Q[k] = A[k] · sin φ[k]
```

This is the complex baseband stream you know from GNU Radio, just sitting at
an IF instead of 0 Hz. An IQ mixer turns it into one real RF signal whose
amplitude is A and whose phase is φ.

## 3. The envelope: why a Gaussian

A square pulse has sharp edges, and sharp edges spread energy over a wide
band. A qubit is not a perfect two-level system: it has a third level close
by, and the chip may have neighbouring qubits. Energy at those frequencies
causes errors. So pulses are smooth, usually Gaussian.

A plain Gaussian cut off at ±2σ still starts at e⁻² ≈ 0.135, a step from
zero. The **lifted Gaussian** subtracts that edge value and rescales, so the
pulse starts and ends at zero. The default ROM holds 40 samples (40 ns) with
σ = 10 samples, as UQ0.16 codes (16-bit unsigned, value = code / 65536):

```text
1065, 3434, 6134, 9171, … 64688, 65441, 65441, 64688, … 9171, 6134, 3434, 1065
```

The first sample is 1.6% of full scale, and the peak is 65441 (the true peak
falls between the two middle samples).

**Area** is what sets the rotation (the qubit model comes in step C1b). The
sum of the ROM codes divided by 65536 is **21.4125** samples. The area under
the smooth curve is **21.4099**. They agree to 0.012%, and requirement
CTL-PLS-005 allows 0.1%.

## 4. Putting it together in fixed point

Each output sample is:

```text
scaled = round(envelope × amplitude, 16 bits)        UQ0.16 × UQ0.16 → UQ0.16
I      = sat14(round(scaled × cos, 18 bits))         × Q1.15 → 14-bit DAC code
Q      = sat14(round(scaled × sin, 18 bits))
```

**Worked example.** Amplitude 0.5 (code 32768) at 100 MHz. At sample 20 the
phase has made 2 turns (plus 8 counts out of 2³²), so the address is 0:
cos = 32767 and sin = 0. The envelope code
there is 65441, so

```text
scaled = (65441 × 32768 + 2¹⁵) >> 16 = 32721
I      = (32721 × 32767 + 2¹⁷) >> 18 = 4090        Q = 0
```

and 8192 × (65441 / 65536) × 0.5 = 4090.06, so the DAC code is right.

### Rounding, and the overflow it caused

"Round" here always means **round half up**: add half of the dropped weight,
then shift right. It is one adder in VHDL, and Python's `>>` floors exactly as
VHDL's `shift_right` on `signed` does, so the model and the RTL compute the
same bits.

The first version of this model had no saturation, because every product is
below full scale. An exhaustive test over all 4096 carrier values found the
flaw: at full envelope and amplitude, 65534 × 32767 / 2¹⁸ = **8191.5**, and
rounding half up makes it **8192**: one more than a 14-bit signed number can
hold. Without saturation it would wrap to −8192, turning the largest positive
sample into the largest negative one. Rounding can overflow even when the
exact value fits. So the output now saturates (requirement CTL-FXP-002), which
changes at most one value by one code. Round half up is also not symmetric:
the negative peak rounds to −8192, while the positive peak saturates at 8191.

## Why the NCO never resets

A qubit has its own clock: its state keeps rotating at the qubit frequency
whether or not a pulse is playing. A pulse's phase only means something
relative to that rotation. So the NCO runs continuously, and a pulse's phase
depends on **when** it starts (the model's `start` argument). If the NCO reset
at the start of every pulse, the phase of each pulse would depend on the gaps
between them, and the qubit would see it as an error. Step C4 builds the
hardware this way.

## Requirements and traceability

Each rule above has an ID in [`docs/control/requirements.md`](../control/requirements.md),
such as CTL-NCO-001 for the frequency formula. Code says `Implements: <ID>`,
tests say `Verifies: <ID>`, and CI rebuilds the
[traceability matrix](../control/traceability.md) from those tags and a test
run. CI fails if a requirement has no code, no test, or a failing test. This
is the DO-178C idea of bidirectional traceability, kept small.

## Check it yourself

```bash
uv run python -c "
from decoherence_lab.control import nco, pulse
f = nco.ftw_for(100e6); print(f, nco.frequency_of(f))
print(nco.nco_samples(f, 4))
e = pulse.envelope_rom(); print(e.sum() / 65536, pulse.lifted_gaussian_area())
print(pulse.pulse_iq(e, 32768, f)[0][20])
"
uv run pytest -q tests/test_nco.py tests/test_pulse.py
```

## Words used here

- **NCO / DDS:** an oscillator built from a phase accumulator and a sine table.
- **FTW (frequency tuning word):** the number added to the phase every cycle.
- **Phase truncation:** using only the top bits of the phase to address the table.
- **I/Q:** the two parts of a complex signal, cos and sin, on two wires.
- **IF (intermediate frequency):** the frequency the FPGA works at before the signal is shifted up to GHz.
- **Envelope:** the shape of a pulse's strength over time.
- **Q1.15, UQ0.16:** 16-bit fixed-point formats, signed with 15 fraction bits and unsigned with 16.
- **Saturation:** clipping a value to the largest one that fits, instead of letting it wrap.
