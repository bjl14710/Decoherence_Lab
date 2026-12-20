"""Decoherence Lab: step through a quantum circuit and watch the amplitudes change.

Run with:  uv run streamlit run app/main.py
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt
import streamlit as st

from decoherence_lab import grover, metrics, plots
from decoherence_lab.circuit import Circuit
from decoherence_lab.circuits import CircuitSpec
from decoherence_lab.gates import Matrix
from decoherence_lab.qiskit_import import import_qiskit_safely
from decoherence_lab.statevector import State, bitstring, probabilities, sample

# Streamlit runs each rerun on a new thread, which crashes Qiskit on Python 3.13
# unless it is first imported this way. Must come before any Qiskit import.
import_qiskit_safely()
from decoherence_lab import noise, results  # noqa: E402
from decoherence_lab.qiskit_bridge import to_qiskit  # noqa: E402

BELL, GHZ, GROVER = "Bell state", "GHZ state", "Grover's search"
# Saved real-hardware runs. The environment variable lets tests point elsewhere.
RESULTS_DIR = Path(os.environ.get("DECOHERENCE_LAB_RESULTS", Path(__file__).parents[1] / "results"))

STAGE_NOTES = {
    "start": "Every qubit starts at 0, so all the amplitude is on the all-zeros bitstring.",
    "superposition": (
        "H on every qubit spreads the amplitude evenly. Every bitstring is now equally likely."
    ),
    "oracle": (
        "The oracle flips the **sign** of the marked item's amplitude. Look at the "
        "probability chart: it has not changed, because (−a)² = a². The mark is invisible "
        "to a measurement at this point."
    ),
    "diffuser": (
        "The diffuser reflects every amplitude about the average (the dashed line in the "
        "*previous* step). The marked item was far below the average, so it lands far above. "
        "The circuit also multiplies everything by −1, which no measurement can detect."
    ),
}


@dataclass(frozen=True)
class Step:
    """One position of the step slider: a label, a note, and the state at that point."""

    label: str
    note: str
    state: State


def main() -> None:
    st.set_page_config(page_title="Decoherence Lab", layout="wide")
    st.title("Decoherence Lab")
    st.caption(
        "Sections 1 to 5 are **simulated** on this computer: 1 to 4 with the project's own "
        "exact NumPy simulator, 5 with noise models. Only section 6 shows results from "
        "**real hardware**, loaded from saved files."
    )

    spec = sidebar_circuit()
    circuit = spec.build()
    marked = None if spec.marked is None else int(spec.marked, 2)
    hardware_runs = [
        run
        for run in results.load_all(RESULTS_DIR)
        if run.is_real and run.status == results.DONE and run.circuit == spec
    ]
    shots = st.sidebar.select_slider("Shots", [100, 500, 1000, 2000, 5000, 10000], value=1000)
    seed = st.sidebar.number_input("Random seed", min_value=0, value=1, step=1)

    st.header("1. The circuit")
    st.caption(
        "Time runs left to right. Qubit 0 is the top wire and the **rightmost** "
        "character of every bitstring below."
    )
    figure = to_qiskit(circuit).draw("mpl", fold=30, scale=0.7)
    st.pyplot(figure, width="content")
    plt.close(figure)

    st.header("2. Step through the math")
    show_steps(circuit, marked)

    st.header("3. Measure")
    show_measurement(circuit, marked, shots, int(seed))

    if spec.rounds is not None:
        st.header("4. Why this many rounds?")
        show_rounds(circuit.num_qubits, spec.rounds)

    st.header("5. Ideal vs. noisy")
    show_noise(circuit, marked, shots, int(seed), hardware_runs[-1:])

    st.header("6. Real hardware")
    show_hardware(spec, circuit, marked, hardware_runs)


def sidebar_circuit() -> CircuitSpec:
    """Draw the circuit controls and return the chosen circuit's description."""
    st.sidebar.header("Circuit")
    choice = st.sidebar.selectbox("Circuit", [BELL, GHZ, GROVER])
    if choice == BELL:
        return CircuitSpec.bell()
    if choice == GHZ:
        return CircuitSpec.ghz(st.sidebar.slider("Qubits", 3, 5, 3))

    n = st.sidebar.slider("Qubits", 2, 4, 3)
    items = [bitstring(i, n) for i in range(2**n)]
    marked = int(st.sidebar.selectbox("Marked item", items, index=len(items) - 3), 2)
    best = grover.optimal_iterations(n)
    rounds = st.sidebar.slider(
        "Rounds", 0, 2 * best + 2, best, help=f"The best number for {n} qubits is {best}."
    )
    return CircuitSpec.grover(n, marked, rounds)


def build_steps(circuit: Circuit, by_stage: bool) -> list[Step]:
    """Return the slider positions: one per stage, or one per gate."""
    if by_stage:
        return [
            Step(label, STAGE_NOTES[label.split()[0]], state)
            for label, state in circuit.run_stages()
        ]
    states = circuit.run()
    steps = [Step("start", STAGE_NOTES["start"], states[0])]
    for number, (op, state) in enumerate(zip(circuit.operations, states[1:], strict=True), 1):
        stage = f" (part of *{op.stage}*)" if op.stage else ""
        steps.append(Step(f"{number}: {op}", f"Gate {number}: `{op}`{stage}.", state))
    return steps


def show_steps(circuit: Circuit, marked: int | None) -> None:
    has_stages = any(op.stage for op in circuit.operations)
    by_stage = has_stages and (
        st.radio("Step by", ["stage", "single gate"], horizontal=True) == "stage"
    )
    steps = build_steps(circuit, by_stage)
    index = st.slider("Step", 0, len(steps) - 1, 0, key=f"step-{by_stage}-{len(steps)}")
    step = steps[index]

    st.subheader(step.label)
    st.markdown(step.note)
    left, right = st.columns(2)
    is_oracle = step.label.startswith("oracle")
    with left:
        st.pyplot(
            plots.plot_amplitudes(
                step.state, marked=marked, show_mean=is_oracle, title="Amplitudes"
            )
        )
    with right:
        st.pyplot(
            plots.plot_probabilities(step.state, marked=marked, title="Probabilities = amplitude²")
        )

    if not by_stage and index > 0:
        op = circuit.operations[index - 1]
        with st.expander(f"The matrix this step multiplied the state by ({op.name})"):
            st.caption(
                f"Acts on qubit(s) {list(op.qubits)}; the first one listed is the least "
                "significant bit of the matrix index."
            )
            st.dataframe(matrix_table(op.matrix), width="content")
    with st.expander("Exact numbers"):
        st.dataframe(amplitude_table(step.state, circuit.num_qubits), width="content")


def show_measurement(circuit: Circuit, marked: int | None, shots: int, seed: int) -> None:
    final = circuit.final_state()
    exact = probabilities(final)
    counts = sample(final, shots, seed)
    st.markdown(
        f"The final state measured **{shots} times** (simulated, seed {seed}). The black "
        "lines are the exact probabilities. The gaps between bars and lines are **shot "
        "noise**: ordinary sampling scatter, present even on a perfect quantum computer."
    )
    chart, numbers = st.columns(2)
    chart.pyplot(
        plots.plot_counts(counts, expected=list(exact), marked=marked, title="Measured counts")
    )
    if marked is not None:
        found = counts.get(bitstring(marked, circuit.num_qubits), 0)
        numbers.metric("Marked item measured", f"{found / shots:.1%}")
        numbers.metric("Exact probability", f"{exact[marked]:.1%}")


def show_rounds(n: int, current: int) -> None:
    best = grover.optimal_iterations(n)
    chances = [grover.success_probability(n, k) for k in range(2 * best + 3)]
    st.markdown(
        "Each round rotates the state a fixed angle towards the marked item. Too many "
        f"rounds rotate past it. For {n} qubits the best count is **{best}**; this circuit "
        f"uses **{current}** (highlighted)."
    )
    chart, _ = st.columns(2)
    chart.pyplot(
        plots.plot_success_by_rounds(
            chances, current=current, title="sin²((2k + 1)·θ), with θ = arcsin(1/√N)"
        )
    )


FAKE_BACKENDS = {
    "FakeTorino": "fake_torino (133 qubits, Heron, native 2-qubit gate: cz)",
    "FakeFez": "fake_fez (156 qubits, Heron, native 2-qubit gate: cz)",
    "FakeBrisbane": "fake_brisbane (127 qubits, Eagle, native 2-qubit gate: ecr)",
    "FakeManilaV2": "fake_manila (5 qubits, retired, native 2-qubit gate: cx)",
}


@st.cache_data(show_spinner="Simulating with noise…")
def noisy_runs(
    _circuit: Circuit,
    circuit_key: tuple[str, ...],
    backend_name: str,
    errors: tuple[float, float, float],
    shots: int,
    seed: int,
) -> list[noise.Run]:
    """Run the circuit three ways. Cached on everything except the circuit object itself,
    which ``circuit_key`` (the list of its gates) stands in for."""
    one_qubit, two_qubit, readout = errors
    return [
        noise.run_ideal(_circuit, shots, seed),
        noise.run_fake_backend(_circuit, backend_name, shots, seed),
        noise.run_custom_noise(
            _circuit,
            shots,
            seed,
            one_qubit_error=one_qubit,
            two_qubit_error=two_qubit,
            readout_error=readout,
        ),
    ]


def show_noise(
    circuit: Circuit,
    marked: int | None,
    shots: int,
    seed: int,
    latest_hardware_run: list[results.RunRecord],
) -> None:
    st.markdown(
        "The same circuit, sampled three ways with Qiskit Aer: with no noise, with the "
        "recorded error rates of a real IBM device, and with a simple noise model you "
        "control. The device run is first **transpiled**: rewritten using only the gates "
        "and qubit connections that device has, which usually makes it much longer."
    )
    if not st.toggle("Run the noise comparison (takes a few seconds)"):
        return
    controls, chart = st.columns([1, 2])
    with controls:
        backend_name = st.selectbox(
            "Device noise model", list(FAKE_BACKENDS), format_func=FAKE_BACKENDS.__getitem__
        )
        st.caption("Custom noise model (chance of error per operation)")
        one_qubit = st.slider("One-qubit gate error (%)", 0.0, 1.0, 0.1, 0.05) / 100
        two_qubit = st.slider("Two-qubit gate error (%)", 0.0, 5.0, 1.0, 0.25) / 100
        readout = st.slider("Readout error (%)", 0.0, 10.0, 2.0, 0.5) / 100

    runs = noisy_runs(
        circuit,
        tuple(str(op) for op in circuit.operations),
        backend_name,
        (one_qubit, two_qubit, readout),
        shots,
        seed,
    )
    n = circuit.num_qubits
    exact = probabilities(circuit.final_state())
    exact_by_bits = {bitstring(i, n): float(p) for i, p in enumerate(exact)}
    series = {run.label: run.counts for run in runs}
    for record in latest_hardware_run:
        series[hardware_label(record)] = record.counts
    with chart:
        st.pyplot(
            plots.plot_distributions(
                series, expected=list(exact), title=f"Fraction of shots ({shots} simulated)"
            )
        )
    st.dataframe(comparison_table(runs, exact_by_bits, marked, n), width="content")
    st.caption(
        "**Distance** is total variation distance from the exact distribution (0 = identical). "
        "**Fidelity** is Hellinger fidelity (1 = identical). The *ideal* row is not exactly "
        "0 and 1 because of shot noise: a noisy row only means something where it is clearly "
        "worse than that row. **Depth** and **two-qubit gates** describe the circuit as "
        "actually executed, after transpiling."
    )


def show_hardware(
    spec: CircuitSpec, circuit: Circuit, marked: int | None, runs: list[results.RunRecord]
) -> None:
    if not runs:
        st.info(
            f"No real-hardware run of this exact circuit ({spec.describe()}) has been saved "
            f"in `{RESULTS_DIR.name}/` yet. Nothing below is shown until one exists: this "
            "section never displays simulated data."
        )
        st.markdown("To plan one (a dry run, which costs nothing), then add `--confirm`:")
        st.code(run_command(spec), language="bash")
        return

    n = circuit.num_qubits
    exact = probabilities(circuit.final_state())
    exact_by_bits = {bitstring(i, n): float(p) for i, p in enumerate(exact)}
    shown = runs[-3:]
    st.markdown(
        f"**{len(runs)} saved run(s)** of this circuit on real IBM hardware. "
        f"Showing the latest {len(shown)}. The black lines are the exact probabilities."
    )
    chart, _ = st.columns(2)
    chart.pyplot(
        plots.plot_distributions(
            {hardware_label(run): run.counts for run in shown},
            expected=list(exact),
            title="Fraction of shots (real hardware)",
        )
    )
    table = {
        "backend": [run.backend for run in shown],
        "date (UTC)": [run.date[:16].replace("T", " ") for run in shown],
        "shots": [str(run.shots) for run in shown],
        "job ID": [run.job_id for run in shown],
        "distance from exact": [
            f"{metrics.total_variation_distance(run.counts, exact_by_bits):.3f}" for run in shown
        ],
        "fidelity to exact": [
            f"{metrics.hellinger_fidelity(run.counts, exact_by_bits):.3f}" for run in shown
        ],
        "depth": [str(run.depth) for run in shown],
        "two-qubit gates": [str(run.two_qubit_gates) for run in shown],
    }
    if marked is not None:
        target = bitstring(marked, n)
        table["marked item measured"] = [
            f"{metrics.success_probability(run.counts, target):.1%}" for run in shown
        ]
    st.dataframe(table, width="content")


def hardware_label(run: results.RunRecord) -> str:
    return f"real: {run.backend}, {run.date[:16].replace('T', ' ')}"


def run_command(spec: CircuitSpec) -> str:
    """The command line that would run this circuit on the least busy real device."""
    parts = ["uv run decoherence-lab run", f"--circuit {spec.name}"]
    if spec.name != "bell":
        parts.append(f"--qubits {spec.num_qubits}")
    if spec.marked is not None:
        parts.append(f"--marked {spec.marked} --rounds {spec.rounds}")
    return " ".join([*parts, "--backend least_busy --shots 1000"])


def comparison_table(
    runs: list[noise.Run], exact: dict[str, float], marked: int | None, num_qubits: int
) -> dict[str, list[str]]:
    table = {
        "run": [run.label for run in runs],
        "distance from exact": [
            f"{metrics.total_variation_distance(run.counts, exact):.3f}" for run in runs
        ],
        "fidelity to exact": [
            f"{metrics.hellinger_fidelity(run.counts, exact):.3f}" for run in runs
        ],
        "depth": [str(run.depth) for run in runs],
        "two-qubit gates": [str(run.two_qubit_gates) for run in runs],
    }
    if marked is not None:
        target = bitstring(marked, num_qubits)
        table["marked item measured"] = [
            f"{metrics.success_probability(run.counts, target):.1%}" for run in runs
        ]
    return table


def amplitude_table(state: State, num_qubits: int) -> dict[str, list[str]]:
    return {
        "bitstring": [bitstring(i, num_qubits) for i in range(state.size)],
        "amplitude": [format_complex(a) for a in state],
        "probability": [f"{p:.6f}" for p in probabilities(state)],
    }


def matrix_table(matrix: Matrix) -> dict[str, list[str]]:
    """One column per matrix column, headed by the input bitstring it acts on."""
    size = matrix.shape[0]
    width = size.bit_length() - 1
    return {
        f"in {bitstring(col, width)}": [format_complex(matrix[row, col]) for row in range(size)]
        for col in range(size)
    }


def format_complex(value: complex) -> str:
    """Show a complex number compactly: real numbers without a ``+0j`` tail."""
    value = complex(round(value.real, 4), round(value.imag, 4))
    if value.imag == 0:
        return f"{value.real:+.4f}"
    if value.real == 0:
        return f"{value.imag:+.4f}j"
    return f"{value.real:+.4f}{value.imag:+.4f}j"


main()
