"""Decoherence Lab: step through a quantum circuit and watch the amplitudes change.

Run with:  uv run streamlit run app/main.py
"""

from __future__ import annotations

from dataclasses import dataclass

import matplotlib.pyplot as plt
import streamlit as st

from decoherence_lab import circuits, grover, plots
from decoherence_lab.circuit import Circuit
from decoherence_lab.gates import Matrix
from decoherence_lab.qiskit_import import import_qiskit_safely
from decoherence_lab.statevector import State, bitstring, probabilities, sample

# Streamlit runs each rerun on a new thread, which crashes Qiskit on Python 3.13
# unless it is first imported this way. Must come before any Qiskit import.
import_qiskit_safely()
from decoherence_lab.qiskit_bridge import to_qiskit  # noqa: E402

BELL, GHZ, GROVER = "Bell state", "GHZ state", "Grover's search"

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
        "Everything on this page is **simulated** exactly by the project's own NumPy "
        "state-vector simulator. No noise model and no real hardware is involved."
    )

    circuit, marked, rounds = sidebar_circuit()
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

    if rounds is not None:
        st.header("4. Why this many rounds?")
        show_rounds(circuit.num_qubits, rounds)


def sidebar_circuit() -> tuple[Circuit, int | None, int | None]:
    """Draw the circuit controls. Return the circuit, and for Grover's search the
    marked item and number of rounds (both None otherwise)."""
    st.sidebar.header("Circuit")
    choice = st.sidebar.selectbox("Circuit", [BELL, GHZ, GROVER])
    if choice == BELL:
        return circuits.bell(), None, None
    if choice == GHZ:
        return circuits.ghz(st.sidebar.slider("Qubits", 3, 5, 3)), None, None

    n = st.sidebar.slider("Qubits", 2, 4, 3)
    items = [bitstring(i, n) for i in range(2**n)]
    marked = int(st.sidebar.selectbox("Marked item", items, index=len(items) - 3), 2)
    best = grover.optimal_iterations(n)
    rounds = st.sidebar.slider(
        "Rounds", 0, 2 * best + 2, best, help=f"The best number for {n} qubits is {best}."
    )
    return grover.grover_circuit(n, marked, rounds), marked, rounds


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
