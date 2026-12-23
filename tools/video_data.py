"""Record the simulated numbers that the narrated videos draw and speak.

    uv run python tools/video_data.py docs/learning/videos/0001-quantum-math \
        docs/learning/videos/0002-fpga-control

Writes `data/math.js` into the first folder and `data/fpga.js` into the second,
and prints the numbers the narration says out loud. Everything is seeded.
"""

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import ArrayLike, NDArray

from decoherence_lab import gates
from decoherence_lab.circuit import Circuit
from decoherence_lab.control import nco, pulse, qubit, readout
from decoherence_lab.grover import grover_circuit, success_probability
from decoherence_lab.statevector import probabilities, sample

PI_PULSE = 30_606  # drive amplitude that turns the virtual qubit from 0 to 1 in 40 ns
SHOTS = 2_000  # readout shots for each state


def math_data() -> dict[str, Any]:
    """Hadamard twice, a Bell pair and Grover's search for 101 on three qubits."""

    def real(values: ArrayLike) -> list[float]:
        return [round(float(v), 5) for v in np.real(values)]

    once = gates.H @ np.array([1, 0])
    # The first stage, |000>, is not drawn. Each diffuser circuit also multiplies the whole
    # state by -1. No measurement can see that, so it is undone here and the drawing shows
    # the textbook signs.
    stages = [
        (label, (-1) ** (k // 2) * state)
        for k, (label, state) in enumerate(grover_circuit(3, 5, 3).run_stages()[1:])
    ]
    return {
        "h1": real(once),
        "h2": real(gates.H @ once),
        "bell": [real(state) for state in Circuit(2).h(0).cx(0, 1).run()],
        "grover": [[label, real(s), real(probabilities(s))] for label, s in stages],
        "success": [round(success_probability(3, k), 5) for k in range(4)],
        "counts": sample(grover_circuit(3, 5, 2).final_state(), 1000, 1),
    }


def drive(
    envelope: NDArray[np.int64], amplitude: int, frequency: float
) -> tuple[NDArray[np.int64], list[list[float]], float]:
    """Play one 40-sample pulse and record the qubit's arrow after each sample."""
    virtual = qubit.VirtualQubit()
    i, q = pulse.pulse_iq(envelope, amplitude, nco.ftw_for(frequency))
    path = [virtual.bloch.tolist()]
    for k in range(len(i)):
        virtual.drive(i[k : k + 1], q[k : k + 1])
        path.append(virtual.bloch.tolist())
    return i, path, virtual.p1


def fpga_data() -> dict[str, Any]:
    """The oscillator, three pulses on the virtual qubit, and 2 x 2000 readouts."""
    ftw = nco.ftw_for(100e6)
    cos, sin = nco.nco_samples(ftw, 41)
    envelope = pulse.envelope_rom()
    i_full, path_full, p_full = drive(envelope, PI_PULSE, 100e6)
    i_half, path_half, p_half = drive(envelope, PI_PULSE // 2, 100e6)
    _, _, p_detuned = drive(envelope, PI_PULSE, 110e6)

    params = readout.ReadoutParams()
    rng = np.random.default_rng(7)
    adc = [readout.adc_samples(np.full(SHOTS, state), 400, params, rng) for state in (0, 1)]
    cal = readout.calibrate(adc[0], adc[1], params.ftw)
    points = [readout.demodulate(a, params.ftw, offset=cal.offset) for a in adc]
    decided = np.concatenate([readout.discriminate(i, cal.threshold) for i, _ in points])
    wave, _ = nco.nco_samples(params.ftw, 400, offset=cal.offset)

    def scaled(values: ArrayLike, unit: float = 1.0, digits: int = 4) -> Any:
        return np.round(np.asarray(values) / unit, digits).tolist()

    return {
        "ftw": ftw,
        "turn": 2**32 / ftw,
        "cos": scaled(cos, 32768),
        "sin": scaled(sin, 32768),
        "env": scaled(envelope, 65536),
        "i": scaled(i_full, 8192),
        "ih": scaled(i_half, 8192),
        "bloch": scaled(path_full),
        "blochh": scaled(path_half),
        "p1": p_full,
        "ph": p_half,
        "p110": p_detuned,
        "adc0": adc[0][0].tolist(),
        "adc1": adc[1][0].tolist(),
        "cum0": scaled(np.cumsum(adc[0][:8] * wave, axis=1)[:, 4::5], 1e9, 3),
        "cum1": scaled(np.cumsum(adc[1][:8] * wave, axis=1)[:, 4::5], 1e9, 3),
        "thr": cal.threshold / 1e9,
        "b0": scaled(np.column_stack(points[0])[:500], 1e9, 3),
        "b1": scaled(np.column_stack(points[1])[:500], 1e9, 3),
        "fid": readout.assignment_fidelity(decided, np.repeat([0, 1], SHOTS)),
    }


def main(math_folder: str, fpga_folder: str) -> None:
    for folder, name, data in (
        (math_folder, "math", math_data()),
        (fpga_folder, "fpga", fpga_data()),
    ):
        target = Path(folder, "data", f"{name}.js")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f"window.{name.upper()}={json.dumps(data)}")
        spoken = ("h1", "h2", "bell", "success", "counts", "p1", "ph", "p110", "fid")
        print(target, {key: data[key] for key in spoken if key in data})


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
