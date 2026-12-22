"""Make the figures and numbers for the C1b learning note, by running the models.

    uv run python tools/control_figures.py [output-folder]

Everything is simulated with fixed seeds, so running it again gives the same
pictures and numbers. Writes ``rabi.png``, ``iq-blobs.png`` and
``fidelity-vs-window.png`` (default folder ``docs/control/figures``) and prints
the numbers the note quotes.
"""

from __future__ import annotations

import dataclasses
import math
import sys
from pathlib import Path

import numpy as np

from decoherence_lab.control import nco, plots, pulse, readout
from decoherence_lab.control.qubit import QubitParams, VirtualQubit, play_pulse, rabi_angle

ROOT = Path(__file__).resolve().parents[1]
SEED = 2026
WINDOWS = [50, 100, 200, 400, 800, 1600, 3200]
SHOTS = 2000


def rabi(out: Path) -> None:
    params = QubitParams()
    envelope = pulse.envelope_rom()
    ftw = nco.ftw_for(params.frequency_hz)
    codes = np.arange(0, 65536, 512)
    p1 = []
    for amplitude in codes:
        qubit = VirtualQubit(params)
        play_pulse(qubit, envelope, int(amplitude), ftw)
        p1.append(qubit.p1)
    pi_code = round(math.pi / rabi_angle(envelope, 1 << 16, params) * (1 << 16))
    qubit = VirtualQubit(params)
    play_pulse(qubit, envelope, pi_code, ftw)
    print(f"envelope area: {envelope.sum() / 2**16:.4f} samples")
    print(f"pi pulse amplitude code: {pi_code} ({pi_code / 2**16:.4f} of full scale)")
    print(f"P(1) after the pi pulse with T1 = 20 us, T2 = 15 us: {qubit.p1:.5f}")
    for frequency in (105e6, 110e6):
        wrong = VirtualQubit(params)
        play_pulse(wrong, envelope, pi_code, nco.ftw_for(frequency))
        print(f"P(1) after the pi pulse at {frequency / 1e6:.0f} MHz: {wrong.p1:.4f}")
    fig = plots.plot_rabi(codes / 2**16, p1, pi_amplitude=pi_code / 2**16)
    fig.savefig(out / "rabi.png")


def blobs(out: Path) -> readout.Discriminator:
    params = readout.ReadoutParams()
    rng = np.random.default_rng(SEED)
    window = 400
    zeros, ones = np.zeros(SHOTS, dtype=np.int64), np.ones(SHOTS, dtype=np.int64)
    adc_0 = readout.adc_samples(zeros, window, params, rng)
    adc_1 = readout.adc_samples(ones, window, params, rng)
    found = readout.calibrate(adc_0, adc_1, params.ftw)
    i_0, q_0 = readout.demodulate(adc_0, params.ftw, offset=found.offset)
    i_1, q_1 = readout.demodulate(adc_1, params.ftw, offset=found.offset)
    print(f"readout FTW: {params.ftw} ({nco.frequency_of(params.ftw):.3f} Hz)")
    print(f"calibrated offset: {found.offset} ({found.offset / 2**32 * 360:.2f} deg)")
    print(f"threshold: {found.threshold}")
    print(f"mean I, |0>: {i_0.mean():.4g}  |1>: {i_1.mean():.4g}  std I |0>: {i_0.std():.4g}")
    print(f"first |1> shot I, Q: {int(i_1[0])}, {int(q_1[0])}")
    fig = plots.plot_iq_blobs(
        i_0,
        q_0,
        i_1,
        q_1,
        threshold=found.threshold,
        title=f"Readout I/Q blobs, {window}-sample window, {SHOTS} shots each (simulated)",
    )
    fig.savefig(out / "iq-blobs.png")
    return found


def fidelity(out: Path) -> None:
    rng = np.random.default_rng(SEED + 1)
    scenarios = {
        "noise only": dataclasses.replace(readout.ReadoutParams(), t1_s=math.inf),
        "noise + T1 = 20 µs": readout.ReadoutParams(),
    }
    results: dict[str, list[float]] = {}
    for label, params in scenarios.items():
        results[label] = []
        for window in WINDOWS:
            zeros, ones = np.zeros(SHOTS, dtype=np.int64), np.ones(SHOTS, dtype=np.int64)
            found = readout.calibrate(
                readout.adc_samples(zeros, window, params, rng),
                readout.adc_samples(ones, window, params, rng),
                params.ftw,
            )
            states = np.repeat([0, 1], SHOTS)
            i_acc, _ = readout.demodulate(
                readout.adc_samples(states, window, params, rng), params.ftw, offset=found.offset
            )
            bits = readout.discriminate(i_acc, found.threshold)
            results[label].append(readout.assignment_fidelity(bits, states))
    print("window  theory(noise only)  " + "  ".join(results))
    for k, window in enumerate(WINDOWS):
        theory = readout.expected_fidelity(scenarios["noise only"], window)
        row = "  ".join(f"{results[label][k]:.4f}" for label in results)
        print(f"{window:6d}  {theory:.4f}              {row}")
    fig = plots.plot_fidelity_vs_window(
        WINDOWS,
        results,
        title=f"Readout fidelity vs integration window, {SHOTS} shots per state (simulated)",
    )
    fig.savefig(out / "fidelity-vs-window.png")


def main(argv: list[str]) -> int:
    out = Path(argv[0]) if argv else ROOT / "docs" / "control" / "figures"
    out.mkdir(parents=True, exist_ok=True)
    rabi(out)
    blobs(out)
    fidelity(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
