"""Record the simulated numbers that the narrated videos draw and speak.

    uv run python tools/video_data.py NAME FOLDER

NAME is one of the keys of ``DATASETS`` below. Writes ``FOLDER/data/NAME.js`` for the
scenes to load, and prints the short results. Everything is seeded and simulated.
``tests/test_video_data.py`` pins the numbers that the narration says out loud.
"""

import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import ArrayLike, NDArray

from decoherence_lab import gates
from decoherence_lab.circuit import Circuit
from decoherence_lab.control import nco, pulse, qubit, readout
from decoherence_lab.grover import grover_circuit, optimal_iterations, success_probability
from decoherence_lab.statevector import State, probabilities, sample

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


def session(*lines: str) -> list[list[str]]:
    """Run each line in turn, and return pairs of the line and its printed value."""
    names: dict[str, Any] = dict(globals())
    shown = []
    for line in lines:
        try:
            shown.append([line, str(eval(line, names))])
        except SyntaxError:  # an assignment, which prints nothing
            exec(line, names)
            shown.append([line, ""])
    return shown


# --- Phase and the Bloch sphere ---


def bloch(state: State) -> list[float]:
    """The point on the Bloch sphere for a one-qubit state: north is 0, south is 1."""
    a, b = state
    cross = np.conj(a) * b
    return [2 * float(cross.real), 2 * float(cross.imag), float(abs(a) ** 2 - abs(b) ** 2)]


def phase_data() -> dict[str, Any]:
    """Named one-qubit states, what a phase does between two Hadamards, and two half pulses."""
    points = {
        "zero": Circuit(1),
        "one": Circuit(1).x(0),
        "plus": Circuit(1).h(0),
        "minus": Circuit(1).x(0).h(0),
        "plus_i": Circuit(1).h(0).s(0),
        "t": Circuit(1).h(0).t(0),
    }
    angles = list(range(0, 361, 5))
    fringe = [
        float(probabilities(Circuit(1).h(0).rz(math.radians(a), 0).h(0).final_state())[1])
        for a in angles
    ]
    envelope = pulse.envelope_rom()
    half_pulses = []
    for offset in (0, 2**30):  # the wave starts at 0 degrees, or a quarter turn later
        virtual = qubit.VirtualQubit()
        path = [virtual.bloch.tolist()]
        i, q = pulse.pulse_iq(envelope, PI_PULSE // 2, nco.ftw_for(100e6), offset=offset)
        for k in range(len(i)):
            virtual.drive(i[k : k + 1], q[k : k + 1])
            path.append(virtual.bloch.tolist())
        half_pulses.append(np.round(path, 4).tolist())
    return {
        "points": {k: np.round(bloch(c.final_state()), 5).tolist() for k, c in points.items()},
        "angles": angles,
        "fringe": np.round(fringe, 5).tolist(),
        "half_pulses": half_pulses,
        "session": session(
            "plus = Circuit(1).h(0)",
            "minus = Circuit(1).h(0).z(0)",
            "probabilities(plus.final_state()).round(2)",
            "probabilities(minus.final_state()).round(2)",
            "probabilities(plus.h(0).final_state()).round(2)",
            "probabilities(minus.h(0).final_state()).round(2)",
        ),
    }


# --- Grover's angle ---


def angle_data() -> dict[str, Any]:
    """The state after each stage as an arrow (everything else, marked), and 13 round counts."""
    stages = grover_circuit(3, 5, 3).run_stages()[1:]
    arrows: list[tuple[str, float, float]] = []
    for k, (label, state) in enumerate(stages):
        real = (-1) ** (k // 2) * state.real  # undo the overall sign, as in math_data
        arrows.append((label, round(float(real[0]) * math.sqrt(7), 5), round(float(real[5]), 5)))
    big = 20
    return {
        "arrows": arrows,
        "degrees": [round(math.degrees(math.atan2(up, across)), 2) for _, across, up in arrows],
        "by_rounds": [
            round(float(probabilities(grover_circuit(3, 5, k).final_state())[5]), 5)
            for k in range(13)
        ],
        "big_items": 2**big,
        "big_rounds": optimal_iterations(big),
        "big_success": success_probability(big, optimal_iterations(big)),
    }


# --- Noise ---


def density(vector: ArrayLike) -> list[list[list[float]]]:
    """The 2 x 2 density matrix for a Bloch vector, each entry as [real, imaginary]."""
    x, y, z = np.asarray(vector, dtype=float)
    rho = np.array([[1 + z, x - 1j * y], [x + 1j * y, 1 - z]]) / 2
    return [[[round(float(c.real), 4), round(float(c.imag), 4)] for c in row] for row in rho]


def noise_data() -> dict[str, Any]:
    """T1 and T2 decay of the virtual qubit, wandering phases, and Grover with device noise."""
    from decoherence_lab import metrics, noise  # needs Qiskit, so only when asked for

    step = 500  # samples of 1 ns
    decays: dict[str, list[list[float]]] = {}
    for name, start in (("one", [0.0, 0.0, -1.0]), ("plus", [1.0, 0.0, 0.0])):
        virtual = qubit.VirtualQubit()
        virtual.bloch = np.array(start)
        path = [virtual.bloch.tolist()]
        for _ in range(120):
            virtual.idle(step)
            path.append(virtual.bloch.tolist())
        decays[name] = np.round(path, 4).tolist()

    # Each run's phase takes small random steps. Their variance is chosen so that the
    # average arrow should shrink as exp(-t / T2).
    rng = np.random.default_rng(7)
    params = qubit.QubitParams()
    dt = step / params.clock_hz
    steps = rng.normal(0, math.sqrt(2 * dt / params.t2_s), size=(4000, 120))
    phases = np.concatenate([np.zeros((4000, 1)), np.cumsum(steps, axis=1)], axis=1)

    circuit = grover_circuit(3, 5, 2)
    runs = {
        "ideal": noise.run_ideal(circuit, 4000, 1),
        "torino": noise.run_fake_backend(circuit, "FakeTorino", 4000, 1),
    }
    return {
        "t1_us": params.t1_s * 1e6,
        "t2_us": params.t2_s * 1e6,
        "time_us": [round(k * step / 1000, 2) for k in range(121)],
        "one": decays["one"],
        "plus": decays["plus"],
        "rho_plus": density([1, 0, 0]),
        "rho_minus": density([-1, 0, 0]),
        "rho_average": density(np.mean([[1, 0, 0], [-1, 0, 0]], axis=0)),
        "phases": np.round(phases[:40], 3).tolist(),
        "average_arrow": np.round(np.abs(np.exp(1j * phases).mean(axis=0)), 4).tolist(),
        "grover": {
            name: {
                "found": metrics.success_probability(run.counts, "101"),
                "counts": run.counts,
                "two_qubit_gates": run.two_qubit_gates,
                "depth": run.depth,
            }
            for name, run in runs.items()
        },
    }


# --- Error correction: the three-qubit repetition code ---
# Qubits 0 to 2 hold the data (0 is the right character). Qubits 3 and 4 hold the two checks.

FIXES = {(0, 0): None, (0, 1): 0, (1, 1): 1, (1, 0): 2}  # (check A, check B): qubit to flip


def encode(one_amplitude: float) -> Circuit:
    """Spread one qubit over three: a|0> + b|1> becomes a|000> + b|111>."""
    return Circuit(5).ry(2 * math.asin(one_amplitude), 0).cx(0, 1).cx(0, 2)


def add_checks(circuit: Circuit) -> Circuit:
    """Check A asks if left and middle differ. Check B asks if middle and right differ."""
    return circuit.cx(2, 3).cx(1, 3).cx(1, 4).cx(0, 4)


def read_checks(state: State) -> dict[tuple[int, int], tuple[float, State]]:
    """For each possible pair of check answers: its chance, and the data it leaves behind."""
    outcomes = {}
    for a, b in FIXES:
        data = state[(a << 3) + (b << 4) :][:8]
        chance = float(np.sum(np.abs(data) ** 2))
        if chance > 1e-12:
            outcomes[a, b] = (chance, data / math.sqrt(chance))
    return outcomes


def code_data() -> dict[str, Any]:
    """Every single flip, a small turn, a sign flip, and how often the code fails."""

    def show(circuit: Circuit) -> list[dict[str, Any]]:
        outcomes = read_checks(add_checks(circuit).final_state())
        return [
            {
                "checks": list(checks),
                "chance": round(chance, 5),
                "state": [[round(float(v.real), 4), round(float(v.imag), 4)] for v in data],
            }
            for checks, (chance, data) in outcomes.items()
        ]

    def fails(flipped: tuple[int, ...]) -> bool:
        circuit = encode(0.8)
        for q in flipped:
            circuit.x(q)
        ((checks, (_, data)),) = read_checks(add_checks(circuit).final_state()).items()
        fix = FIXES[checks]
        index = 0 if fix is None else 1 << fix
        return not math.isclose(abs(data[index]), 0.6, abs_tol=1e-9)

    patterns = [tuple(q for q in range(3) if pattern >> q & 1) for pattern in range(8)]
    bad = [p for p in patterns if fails(p)]

    def failure_rate(p: float) -> float:
        return sum(p ** len(b) * (1 - p) ** (3 - len(b)) for b in bad)

    return {
        "clean": show(encode(0.8)),
        "flip": [show(encode(0.8).x(q)) for q in range(3)],
        "turn": show(encode(0.8).rx(2 * math.asin(math.sqrt(0.1)), 1)),
        "sign": show(encode(0.8).z(1)),
        "bad_patterns": [list(b) for b in bad],
        "session": session(
            "qubit = encode(0.8).x(1)  # the middle one flips",
            "((checks, (chance, state)),) = read_checks(add_checks(qubit).final_state()).items()",
            "checks",
            "FIXES[checks]",
            "state.real.round(2)",
        ),
        "rates": [[p / 100, round(failure_rate(p / 100), 6)] for p in range(0, 61)],
    }


# --- Shor's algorithm for 15 ---


def controlled_turn(circuit: Circuit, angle: float, a: int, b: int) -> None:
    """Turn the amplitude by ``angle`` where both qubits are 1 (up to a global phase)."""
    circuit.rz(angle / 2, a).rz(angle / 2, b).cx(a, b).rz(-angle / 2, b).cx(a, b)


def fourier(num_qubits: int) -> Circuit:
    """The quantum Fourier transform."""
    circuit = Circuit(num_qubits)
    for q in reversed(range(num_qubits)):
        circuit.h(q)
        for other in range(q):
            controlled_turn(circuit, math.pi / 2 ** (q - other), other, q)
    for q in range(num_qubits // 2):  # reverse the bit order
        r = num_qubits - 1 - q
        circuit.cx(q, r).cx(r, q).cx(q, r)
    return circuit


def shor_data() -> dict[str, Any]:
    """Find the period of 7**x mod 15 with four counting qubits, then the factors."""
    base, number, bits = 7, 15, 4
    size = 2**bits
    powers = [base**x % number for x in range(size)]
    # The state after the modular multiplication, written down from the table instead of
    # built from gates: every x with amplitude 1/4, next to its own power.
    joint = np.zeros((number, size), dtype=np.complex128)
    joint[powers, range(size)] = 1 / math.sqrt(size)

    after: dict[int, list[float]] = {}
    for value in sorted(set(powers)):  # one outcome of reading the power
        comb = joint[value] / np.linalg.norm(joint[value])
        after[value] = np.round(probabilities(fourier(bits).final_state(comb)), 5).tolist()

    comb = joint[4] / np.linalg.norm(joint[4])
    winding = {
        k: [
            [round(float(z.real), 4), round(float(z.imag), 4)]
            for z in (np.exp(2j * np.pi * k * x / size) for x in range(size) if abs(comb[x]) > 0)
        ]
        for k in range(size)
    }
    period = powers.index(1, 1)
    half = base ** (period // 2)
    return {
        "powers": powers,
        "comb": np.round(np.abs(comb), 5).tolist(),
        "after": after,
        "winding": winding,
        "period": period,
        "factors": [math.gcd(half - 1, number), math.gcd(half + 1, number)],
        "fourier_gates": {
            "hadamards": bits,
            "turns": bits * (bits - 1) // 2,
        },
        "session": session(
            "comb = np.isin(range(16), [2, 6, 10, 14]) / 2",
            "chances = probabilities(fourier(4).final_state(comb.astype(complex)))",
            "np.flatnonzero(chances > 0.01)",
            "math.gcd(7**2 - 1, 15), math.gcd(7**2 + 1, 15)",
        ),
        "reads": sample(fourier(bits).final_state(comb), 1000, 1),
    }


DATASETS = {
    "math": math_data,
    "fpga": fpga_data,
    "phase": phase_data,
    "angle": angle_data,
    "noise": noise_data,
    "code": code_data,
    "shor": shor_data,
}


def main(name: str, folder: str) -> None:
    data = DATASETS[name]()
    target = Path(folder, "data", f"{name}.js")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(f"window.{name.upper()}={json.dumps(data)}")
    print(target)
    for key, value in data.items():
        if len(text := json.dumps(value)) < 400:
            print(f"  {key}: {text}")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in DATASETS:
        sys.exit(f"{__doc__}\nNAME: {', '.join(DATASETS)}")
    main(*sys.argv[1:])
