# 7. The virtual qubit and how we read it

> Everything in this note is a **simulation**. The qubit and the readout
> resonator are float models with made-up but plausible parameters; no real
> qubit or hardware is involved. Numbers come from
> `uv run python tools/control_figures.py` (seeded, so they repeat), run on
> 2026-12-22.

## The idea in one paragraph

Note 6 built the transmitter: NCO, envelope and amplitude make I/Q samples for
a DAC. This note builds the two things on the other end. The **virtual qubit**
is a receiver tuned to the qubit's own frequency: it takes the I/Q samples,
and if they are at the right frequency it turns its state by an angle set by
the pulse's area, about an axis set by the pulse's phase. **Readout** goes the
other way: a probe tone bounces off a resonator whose response depends on the
qubit's state, an ADC samples it, and a bit-exact digital down-converter plus
integrate-and-dump turns thousands of noisy samples into one point on the I/Q
plane. One compare on that point gives the bit.

| Quantum term | What it is in SDR terms |
|---|---|
| Rotating frame | Mixing down by the qubit's frequency: you look at the drive as the qubit "hears" it |
| Rabi rate | Gain: how many turns per second full-scale drive gives |
| Detuning | Tuning error between transmitter and receiver |
| Dispersive readout | The channel's phase response depends on the qubit's state |
| Demodulation + integration | DDC followed by integrate-and-dump (a matched filter for a constant tone) |
| Discriminator | Slicer / decision threshold |
| Assignment fidelity | 1 − average symbol error rate, for 2 symbols |

## 1. The qubit as a state that turns

Note 1 described a qubit as two complex amplitudes. For one qubit there is an
equivalent picture that is easier to drive: the **Bloch vector**, a point
(x, y, z) on or inside a ball of radius 1.

- z = +1 is |0⟩ (top of the ball), z = −1 is |1⟩ (bottom).
- **P(1) = (1 − z) / 2.** At the equator P(1) is 0.5.
- x and y hold the phase between the two amplitudes.

A gate is a **rotation** of this vector. The model
([`control/qubit.py`](../../src/decoherence_lab/control/qubit.py)) does it one
DAC sample at a time:

1. **Mix down to the qubit's frequency.** For sample *k* (counted from reset),
   `c = (I + jQ) / 8192 × e^(−j 2π f_q k / f_clk)`. With f_q = 100 MHz and a
   drive at 100 MHz, the NCO's turning and the mix-down's turning cancel and
   `c` holds still: the pulse looks like a slowly changing constant.
2. **Turn** the Bloch vector about the axis (Re c, Im c, 0) by
   `2π × f_R × |c| / f_clk`, where f_R is the **Rabi rate** at full scale
   (here 50 MHz: full-scale drive turns the vector 50 million times a second).

So the pulse's **phase picks the axis** (0° = X, 90° = Y) and its **area picks
the angle**:

```text
θ = 2π × f_R × area × amplitude / f_clk
  = 2π × 50e6 × 21.4125 × amplitude / 1e9      (area of the 40-sample envelope, in samples)
  = 6.727 × amplitude  radians
```

A **π pulse** (θ = π, |0⟩ → |1⟩) needs amplitude π / 6.727 = 0.467 of full
scale: amplitude code **30606**. The model, with T1 = 20 µs and T2 = 15 µs,
ends that pulse at **P(1) = 0.99888**, not 1, because the qubit starts to decay
during the 40 ns pulse (40 ns / 20 µs ≈ 0.002, and on average it spends about
half the pulse excited).

Sweep the amplitude and P(1) goes up and down as sin²(θ/2): a **Rabi
oscillation**. In C6 the closed loop will do exactly this sweep to *find* the
π amplitude.

![Rabi oscillation (simulated)](../control/figures/rabi.png)

## 2. Driving at the wrong frequency

Step 1 is why the model must never assume the drive is on resonance. If the
NCO is set to 110 MHz and the qubit sits at 100 MHz, `c` turns at 10 MHz: 0.4
of a turn during the 40 ns pulse. The rotations from the start and the end of
the pulse point in different directions and partly cancel, like integrating a
tone through a receiver that is 10 MHz off tune.

| Drive frequency | P(1) after the π pulse |
|---|---|
| 100 MHz (on resonance) | 0.99888 |
| 105 MHz | 0.9316 |
| 110 MHz | 0.7527 |

A test checks this (CTL-QBT-004): with a square pulse it compares against the
textbook **generalized Rabi formula**, P(1) = Ω²/(Ω² + Δ²) · sin²(√(Ω² + Δ²) t/2),
and it has a negative test that a wrong tuning word misses.

## 3. T1 and T2

Real qubits leak (note 4 met these as noise channels):

- **T1** (energy relaxation): |1⟩ decays to |0⟩. z creeps back to +1:
  `z(τ) = 1 − (1 − z) e^(−τ/T1)`.
- **T2** (dephasing): the phase is forgotten. x and y shrink: `× e^(−τ/T2)`.
- T2 can be at most 2 × T1. The model rejects anything else.

The model applies both during pulses and during idle time, every sample.

## 4. Reading the qubit: dispersive readout

You cannot look at a Bloch vector. Real qubits are read through a **readout
resonator**: a microwave resonator coupled to the qubit, whose resonant
frequency shifts a little depending on whether the qubit is in |0⟩ or |1⟩
(the shift is called **dispersive**). Send a probe tone near the resonator's
frequency and the tone comes back with a slightly different phase for each
state: the same channel, with a state-dependent phase response.

The model ([`control/readout.py`](../../src/decoherence_lab/control/readout.py))
reduces this to one complex number per state, in ADC codes:

| | Amplitude | Phase |
|---|---|---|
| response to \|0⟩ | 1000 codes | −30° |
| response to \|1⟩ | 1000 codes | +30° |
| noise on every sample | 2000 codes (standard deviation) | |

Each ADC sample is `rint(Re(response × e^(jθ_k)) + noise)`, saturated to 14
bits, where θ_k is the readout NCO's phase (readout IF 50 MHz). The noise is
twice the signal, so a single sample says almost nothing. A shot that starts in
|1⟩ may also decay to |0⟩ part-way through (T1 = 20 µs), and from then on it
looks like a |0⟩.

## 5. The demodulator: DDC plus integrate-and-dump

This half is bit-exact, because it becomes VHDL in C5. For each shot:

```text
I = Σ x_k × cos_k        Q = −Σ x_k × sin_k        (k = 0 … N−1)
```

cos and sin are the readout NCO's Q1.15 outputs, x is the 14-bit ADC code.
Multiplying by cos − j·sin is mixing down by the NCO (e^(−jθ)); summing is
integrate-and-dump, which for a constant tone is the matched filter. Each
product is 14 × 16 = 30 bits, nothing is rounded, and the sums live in
**48-bit** accumulators (the width of a DSP48E2's accumulator). The worst case
over the longest allowed window, 2¹⁸ samples, is
2¹⁸ × 8192 × 32767 ≈ 7.0 × 10¹³ < 2⁴⁷ ≈ 1.4 × 10¹⁴, so overflow is impossible;
longer windows are refused (CTL-RDO-003).

Why the sum grows like N but the noise like √N: the signal part of
`x × cos` has a steady average of `Re(response) / 2` (times 32767), so it adds
up in a straight line. The noise part has average 0 and adds up like a random
walk. Ten times longer integration: 10× the signal, √10 ≈ 3.2× the noise.

## 6. Turning the plane, and the threshold

The demodulated point for |1⟩ sits at about `32767 × N / 2 × response_1`.
Adding a **phase offset** θ to the readout NCO turns every point by −θ (the same
offset input as in note 6, now used on the receive side). Calibration
(`readout.calibrate`) measures the two centres from shots prepared in |0⟩ and
in |1⟩, chooses θ = the angle of (centre 1 − centre 0), so that the line between
them lies along +I, and puts the **threshold** halfway between the two mean
values of I. After that the discriminator is a single 48-bit compare:
**bit = 1 if I > threshold.**

With a 400-sample window and 2000 shots per state:

| Quantity | Value | Check by hand |
|---|---|---|
| calibrated offset | 90.44° | the responses are at ±30°, so their difference points at 90° |
| mean I, \|0⟩ | −3.32 × 10⁹ | −32767 × 400/2 × 1000 × sin 30° = −3.28 × 10⁹ |
| mean I, \|1⟩ | +3.13 × 10⁹ | +3.28 × 10⁹, pulled in by shots that decayed |
| spread of I (std) | 9.32 × 10⁸ | 2000 × 32767 × √(400/2) = 9.27 × 10⁸ |
| threshold | −95,851,147 | about halfway |

![I/Q blobs (simulated)](../control/figures/iq-blobs.png)

Both blobs sit at Q ≈ −5.7 × 10⁹, not 0: the part the two responses have in
common (1000 × cos 30° = 866 codes) does not help tell them apart, and after
the 90° turn it lands on −Q. Only the I direction matters, which is why one
compare is enough. The orange dots that wander left are |1⟩ shots that decayed
during the window.

## 7. How long to listen

**Assignment fidelity** is `1 − (P(read 1 | was 0) + P(read 0 | was 1)) / 2`:
1 is perfect, 0.5 is a coin toss. With noise only, theory says each state is
misread with probability `Q(|S₁ − S₀| √(N/8) / σ)` (Q is the Gaussian tail; the
derivation is in [requirements.md](../control/requirements.md#where-the-error-bounds-come-from)).
Measured, with 2000 shots per state:

| Window (samples = ns) | Theory, noise only | Measured, noise only | Measured, noise + T1 = 20 µs |
|---|---|---|---|
| 50 | 0.8944 | 0.8898 | 0.8848 |
| 100 | 0.9615 | 0.9600 | 0.9577 |
| 200 | 0.9938 | 0.9942 | 0.9910 |
| 400 | 0.9998 | 1.0000 | **0.9960** |
| 800 | 1.0000 | 1.0000 | 0.9888 |
| 1600 | 1.0000 | 1.0000 | 0.9780 |
| 3200 | 1.0000 | 1.0000 | 0.9657 |

![Readout fidelity vs window (simulated)](../control/figures/fidelity-vs-window.png)

Without decay, listening longer always helps. With decay there is a **best
window**: too short and the noise wins, too long and the qubit relaxes while
you are still listening. Here it peaks near 400 ns at 0.996. This is the
trade-off real readout is tuned around, and the reason the C6 experiments will
not just integrate "as long as possible". (The "1.0000" at 400 samples means
no errors in 4000 shots; theory expects about one.)

## What the model leaves out (on purpose)

- The resonator responds instantly. A real one takes time to ring up and down.
- No amplifier chain, no leakage, no states above |1⟩.
- Each DAC sample acts as an instant; the DAC's hold, images and filters are
  ignored, and the I/Q mixer is ideal.
- One qubit, one readout tone. Multiplexed readout is in the roadmap's
  "later" list.

## Requirements and tests

Twelve new requirements (CTL-QBT-001 … 006, CTL-RDO-001 … 006) in
[requirements.md](../control/requirements.md), each traced to code and tests in
the [matrix](../control/traceability.md). The physics checks compare against
closed-form answers (Rabi formula, generalized Rabi formula, exponential decay,
the Gaussian error formula); the demodulator is compared against a plain Python
loop, sample for sample.

## Check it yourself

```bash
uv run pytest -q tests/test_qubit.py tests/test_readout.py
uv run python tools/control_figures.py     # prints the numbers above and redraws the figures
```

## Words used here

- **Bloch vector:** (x, y, z) picture of one qubit; z = +1 is |0⟩, z = −1 is |1⟩.
- **Rotating frame:** the drive as seen after mixing down by the qubit's frequency.
- **Rabi rate / Rabi oscillation:** how fast a drive turns the qubit; P(1) going
  up and down as you sweep pulse area.
- **π pulse:** a pulse that turns |0⟩ into |1⟩.
- **Detuning:** drive frequency minus qubit frequency.
- **T1 / T2:** energy relaxation time / dephasing time.
- **Readout resonator, dispersive shift:** the resonator whose response depends
  on the qubit's state, and the size of that dependence.
- **Integrate-and-dump:** add up N demodulated samples, output the sum, start again.
- **Discriminator:** the threshold compare that turns an I/Q point into a bit.
- **Assignment fidelity:** 1 minus the average misread rate of the two states.
