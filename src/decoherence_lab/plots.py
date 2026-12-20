"""Static matplotlib charts of amplitudes, probabilities and measurement counts.

Every function returns a new :class:`matplotlib.figure.Figure` and touches no
global pyplot state, so they are safe to call from tests and from the app.
Needs the ``gui`` extra.

The vertical scale is fixed (amplitudes -1..1, probabilities 0..1) so that
charts of consecutive steps can be compared by eye.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import Patch

from decoherence_lab.metrics import normalize
from decoherence_lab.statevector import State, bitstring, num_qubits, probabilities

# Two colours that stay distinguishable under colour-blindness, on white.
BLUE = "#257de0"
ORANGE = "#f47230"
AQUA = "#00b894"
YELLOW = "#f2a600"
# Fixed order for charts that compare several runs: the same position always
# gets the same colour.
SERIES_COLOURS = (BLUE, ORANGE, AQUA, YELLOW)
TEXT = "#191919"
MUTED = "#666666"
GRID = "#e6e6e6"

_LABEL_EVERY_BAR_UP_TO = 8


def plot_amplitudes(
    state: State, *, marked: int | None = None, show_mean: bool = False, title: str = ""
) -> Figure:
    """Bar chart of each basis state's amplitude (real part; imaginary too if present).

    ``marked`` highlights one bar. ``show_mean`` draws the average amplitude as
    a dashed line, which is the line Grover's diffuser reflects about.
    """
    n = num_qubits(state)
    labels = [bitstring(i, n) for i in range(state.size)]
    fig, ax = _new_axes(title, "amplitude", (-1.08, 1.08), labels)
    has_imaginary = bool(np.abs(state.imag).max() > 1e-9)
    positions = np.arange(state.size)

    if has_imaginary:
        ax.bar(positions - 0.2, state.real, width=0.38, color=BLUE, label="real part")
        ax.bar(positions + 0.2, state.imag, width=0.38, color=AQUA, label="imaginary part")
    else:
        bars = ax.bar(positions, state.real, width=0.7, color=_colours(state.size, marked))
        _label_bars(ax, bars, state.real.tolist(), "{:+.3f}")
    ax.axhline(0, color=MUTED, linewidth=0.8)

    if show_mean:
        mean = float(state.real.mean())
        ax.axhline(mean, color=TEXT, linewidth=1, linestyle="--", label=f"average = {mean:+.3f}")
    _legend(ax, None if has_imaginary else marked)
    return fig


def plot_probabilities(state: State, *, marked: int | None = None, title: str = "") -> Figure:
    """Bar chart of the chance of measuring each basis state."""
    n = num_qubits(state)
    probs = probabilities(state)
    labels = [bitstring(i, n) for i in range(state.size)]
    fig, ax = _new_axes(title, "probability", (0, 1.08), labels)
    bars = ax.bar(np.arange(state.size), probs, width=0.7, color=_colours(state.size, marked))
    _label_bars(ax, bars, probs.tolist(), "{:.3f}")
    _legend(ax, marked)
    return fig


def plot_counts(
    counts: Mapping[str, int],
    *,
    expected: Sequence[float] | None = None,
    marked: int | None = None,
    title: str = "",
) -> Figure:
    """Bar chart of measured counts for every bitstring, including those never seen.

    ``expected`` is the exact probability of each basis state. It is drawn as
    a short black line at ``probability * shots`` so that shot noise (the gap
    between bar and line) is visible.
    """
    if not counts:
        raise ValueError("counts is empty")
    n = len(next(iter(counts)))
    shots = sum(counts.values())
    labels = [bitstring(i, n) for i in range(2**n)]
    values = [counts.get(label, 0) for label in labels]
    fig, ax = _new_axes(title, f"count (of {shots} shots)", (0, shots * 1.08), labels)
    positions = np.arange(len(labels))
    bars = ax.bar(positions, values, width=0.7, color=_colours(len(labels), marked))
    _label_bars(ax, bars, values, "{:d}")
    if expected is not None:
        if len(expected) != len(labels):
            raise ValueError(f"expected needs {len(labels)} probabilities, got {len(expected)}")
        ax.hlines(
            [p * shots for p in expected],
            positions - 0.42,
            positions + 0.42,
            color=TEXT,
            linewidth=1.5,
            label="exact probability × shots",
        )
    _legend(ax)
    return fig


def plot_distributions(
    series: Mapping[str, Mapping[str, float]],
    *,
    expected: Sequence[float] | None = None,
    title: str = "",
) -> Figure:
    """Grouped bar chart comparing up to four runs of the same circuit.

    ``series`` maps a run's name to its counts (or probabilities); each is
    normalized, so runs with different shot counts can be compared. ``expected``
    is the exact probability of each basis state, drawn as a black line across
    each group.
    """
    if not 1 <= len(series) <= len(SERIES_COLOURS):
        raise ValueError(f"can compare 1 to {len(SERIES_COLOURS)} runs, got {len(series)}")
    n = len(next(iter(next(iter(series.values())))))
    labels = [bitstring(i, n) for i in range(2**n)]
    fig, ax = _new_axes(title, "fraction of shots", (0, 1.08), labels)
    positions = np.arange(len(labels))
    group_width = 0.8
    bar_width = group_width / len(series)
    for index, (name, distribution) in enumerate(series.items()):
        fractions = normalize(distribution)
        offset = (index - (len(series) - 1) / 2) * bar_width
        ax.bar(
            positions + offset,
            [fractions.get(label, 0.0) for label in labels],
            width=bar_width * 0.9,
            color=SERIES_COLOURS[index],
            label=name,
        )
    if expected is not None:
        if len(expected) != len(labels):
            raise ValueError(f"expected needs {len(labels)} probabilities, got {len(expected)}")
        ax.hlines(
            list(expected),
            positions - group_width / 2,
            positions + group_width / 2,
            color=TEXT,
            linewidth=1.2,
            label="exact",
        )
    # Run names are long, so this legend goes below the plot, two per row,
    # and the title no longer needs room for a legend above.
    ax.set_title(title, fontsize=10, color=TEXT, loc="left", pad=8)
    ax.legend(frameon=False, fontsize=8, ncols=2, loc="upper left", bbox_to_anchor=(0, -0.16))
    return fig


def plot_success_by_rounds(chances: Sequence[float], *, current: int, title: str = "") -> Figure:
    """Bar chart of Grover's success probability after 0, 1, 2, ... rounds."""
    labels = [str(k) for k in range(len(chances))]
    fig, ax = _new_axes(title, "chance of success", (0, 1.08), labels)
    ax.set_xlabel("rounds", fontsize=9, color=MUTED)
    bars = ax.bar(
        np.arange(len(chances)), chances, width=0.7, color=_colours(len(chances), current)
    )
    _label_bars(ax, bars, chances, "{:.3f}")
    return fig


def _new_axes(
    title: str, ylabel: str, ylim: tuple[float, float], labels: Sequence[str]
) -> tuple[Figure, Axes]:
    fig = Figure(figsize=(5.2, 3.1), dpi=150, layout="constrained", facecolor="white")
    ax = fig.subplots()
    ax.set_title(title, fontsize=10, color=TEXT, loc="left", pad=22)
    ax.set_ylabel(ylabel, fontsize=9, color=MUTED)
    ax.set_ylim(*ylim)
    ax.set_xticks(np.arange(len(labels)), labels)
    crowded = len(labels) > _LABEL_EVERY_BAR_UP_TO
    ax.tick_params(axis="x", labelsize=7 if crowded else 9, labelrotation=90 if crowded else 0)
    ax.tick_params(axis="y", labelsize=8)
    ax.tick_params(colors=MUTED, length=0)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    return fig, ax


def _colours(count: int, highlighted: int | None) -> list[str]:
    return [ORANGE if i == highlighted else BLUE for i in range(count)]


def _legend(ax: Axes, marked: int | None = None) -> None:
    """Put the legend, if there is anything to show, above the plot and out of the bars' way."""
    handles, _ = ax.get_legend_handles_labels()
    if marked is not None:
        handles += [
            Patch(color=ORANGE, label="marked item"),
            Patch(color=BLUE, label="other items"),
        ]
    if handles:
        ax.legend(
            handles=handles,
            frameon=False,
            fontsize=8,
            ncols=3,
            loc="lower left",
            bbox_to_anchor=(0, 1),
            borderaxespad=0.2,
            handlelength=1.4,
            columnspacing=1.2,
        )


def _label_bars(ax: Axes, bars: object, values: Sequence[float], template: str) -> None:
    """Write the value on each bar, but only when there are few enough to read."""
    if len(values) > _LABEL_EVERY_BAR_UP_TO:
        return
    ax.bar_label(
        bars,  # type: ignore[arg-type]
        labels=[template.format(v) for v in values],
        fontsize=8,
        color=TEXT,
        padding=2,
    )
