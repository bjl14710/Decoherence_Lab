"""Charts for the control layer: Rabi curve, I/Q blobs, readout fidelity vs integration time.

Every chart shows simulated data, and its title says so. Like
:mod:`decoherence_lab.plots`, each function returns a new
:class:`~matplotlib.figure.Figure` and touches no global pyplot state. Needs
the ``gui`` extra.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from matplotlib.axes import Axes
from matplotlib.figure import Figure
from numpy.typing import ArrayLike

from decoherence_lab.plots import BLUE, GRID, MUTED, ORANGE, SERIES_COLOURS, TEXT


def plot_rabi(
    amplitudes: ArrayLike,
    p1: ArrayLike,
    *,
    pi_amplitude: float | None = None,
    title: str = "Rabi oscillation (simulated)",
) -> Figure:
    """P(1) after one pulse, against the pulse amplitude (0 to 1 of full scale)."""
    fig, ax = _new_axes(title, "pulse amplitude (fraction of full scale)", "P(1)")
    ax.plot(amplitudes, p1, color=BLUE, linewidth=2)
    ax.set_ylim(-0.03, 1.03)
    if pi_amplitude is not None:
        ax.axvline(pi_amplitude, color=MUTED, linewidth=1, linestyle="--")
        ax.annotate(
            f"π pulse: {pi_amplitude:.3f}",
            (pi_amplitude, 1.0),
            xytext=(6, -12),
            textcoords="offset points",
            fontsize=8,
            color=TEXT,
        )
    return fig


def plot_iq_blobs(
    i_0: ArrayLike,
    q_0: ArrayLike,
    i_1: ArrayLike,
    q_1: ArrayLike,
    *,
    threshold: float | None = None,
    title: str = "Readout I/Q blobs (simulated)",
) -> Figure:
    """Scatter of demodulated (I, Q) points: shots prepared in |0⟩ and in |1⟩.

    ``threshold`` draws the discriminator's line: points to its right read as 1.
    """
    fig, ax = _new_axes(title, "I (accumulator units)", "Q (accumulator units)")
    for i, q, colour, label in (
        (i_0, q_0, BLUE, "prepared |0⟩"),
        (i_1, q_1, ORANGE, "prepared |1⟩"),
    ):
        ax.scatter(i, q, s=5, color=colour, alpha=0.35, linewidths=0, label=label)
    if threshold is not None:
        ax.axvline(threshold, color=TEXT, linewidth=1, linestyle="--", label="threshold")
    ax.set_aspect("equal", adjustable="datalim")
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    legend = ax.legend(fontsize=8, frameon=False, loc="upper left", markerscale=3)
    for handle in legend.legend_handles:
        if handle is not None:
            handle.set_alpha(1)
    return fig


def plot_fidelity_vs_window(
    windows: Sequence[int],
    fidelity: Mapping[str, Sequence[float]],
    *,
    title: str = "Readout fidelity vs integration window (simulated)",
) -> Figure:
    """One line per scenario: assignment fidelity against window length in samples."""
    fig, ax = _new_axes(title, "integration window (samples = ns at 1 GS/s)", "assignment fidelity")
    for (label, values), colour in zip(fidelity.items(), SERIES_COLOURS, strict=False):
        ax.plot(windows, values, color=colour, linewidth=2, marker="o", markersize=4)
        ax.annotate(
            label,
            (windows[-1], values[-1]),
            xytext=(6, 0),
            textcoords="offset points",
            fontsize=8,
            color=TEXT,
            va="center",
        )
    ax.set_xscale("log")
    ax.set_xticks(list(windows), [str(window) for window in windows])
    ax.minorticks_off()
    ax.set_xlim(windows[0] * 0.85, windows[-1] * 3)  # room on the right for the line labels
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    return fig


def _new_axes(title: str, xlabel: str, ylabel: str) -> tuple[Figure, Axes]:
    fig = Figure(figsize=(5.6, 3.6), dpi=150, layout="constrained", facecolor="white")
    ax = fig.subplots()
    ax.set_title(title, fontsize=10, color=TEXT, loc="left")
    ax.set_xlabel(xlabel, fontsize=9, color=MUTED)
    ax.set_ylabel(ylabel, fontsize=9, color=MUTED)
    ax.tick_params(labelsize=8, colors=MUTED, length=0)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.xaxis.get_offset_text().set_fontsize(8)
    ax.yaxis.get_offset_text().set_fontsize(8)
    return fig, ax
