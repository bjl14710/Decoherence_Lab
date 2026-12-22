"""Charts: the bars must show the numbers they claim to show."""

import io

import numpy as np
import pytest
from matplotlib.figure import Figure

from decoherence_lab import plots
from decoherence_lab.circuits import bell
from decoherence_lab.grover import grover_circuit
from decoherence_lab.statevector import probabilities


def bar_heights(fig: Figure) -> list[float]:
    return [patch.get_height() for patch in fig.axes[0].patches]


def bar_colours(fig: Figure) -> list[str]:
    from matplotlib.colors import to_hex

    return [to_hex(patch.get_facecolor()) for patch in fig.axes[0].patches]


def tick_labels(fig: Figure) -> list[str]:
    return [tick.get_text() for tick in fig.axes[0].get_xticklabels()]


def legend_labels(fig: Figure) -> list[str]:
    legend = fig.axes[0].get_legend()
    return [] if legend is None else [text.get_text() for text in legend.get_texts()]


def test_probability_bars_match_the_state() -> None:
    state = bell().final_state()
    fig = plots.plot_probabilities(state)
    np.testing.assert_allclose(bar_heights(fig), [0.5, 0, 0, 0.5], atol=1e-12)
    assert tick_labels(fig) == ["00", "01", "10", "11"]
    assert legend_labels(fig) == []


def test_marked_item_gets_its_own_colour_and_a_legend() -> None:
    fig = plots.plot_probabilities(grover_circuit(2, 0b10).final_state(), marked=0b10)
    assert bar_colours(fig) == [plots.BLUE, plots.BLUE, plots.ORANGE, plots.BLUE]
    assert legend_labels(fig) == ["marked item", "other items"]


def test_amplitude_bars_keep_their_sign() -> None:
    oracle_state = dict(grover_circuit(2, 0b11).run_stages())["oracle 1"]
    fig = plots.plot_amplitudes(oracle_state, marked=0b11)
    np.testing.assert_allclose(bar_heights(fig), [0.5, 0.5, 0.5, -0.5], atol=1e-12)


def test_mean_line_sits_at_the_average_amplitude() -> None:
    oracle_state = dict(grover_circuit(2, 0b11).run_stages())["oracle 1"]
    fig = plots.plot_amplitudes(oracle_state, marked=0b11, show_mean=True)
    assert legend_labels(fig)[0] == "average = +0.250"
    dashed = [line for line in fig.axes[0].lines if line.get_linestyle() == "--"]
    assert len(dashed) == 1
    assert dashed[0].get_ydata()[0] == pytest.approx(0.25)


def test_complex_amplitudes_get_real_and_imaginary_bars() -> None:
    state = np.array([0.6, 0.8j], dtype=np.complex128)
    fig = plots.plot_amplitudes(state)
    np.testing.assert_allclose(bar_heights(fig), [0.6, 0.0, 0.0, 0.8])
    assert legend_labels(fig) == ["real part", "imaginary part"]


def test_counts_chart_includes_bitstrings_that_were_never_measured() -> None:
    fig = plots.plot_counts({"00": 493, "11": 507})
    assert tick_labels(fig) == ["00", "01", "10", "11"]
    assert bar_heights(fig) == [493, 0, 0, 507]


def test_counts_chart_marks_the_exact_expectation() -> None:
    fig = plots.plot_counts({"00": 493, "11": 507}, expected=[0.5, 0, 0, 0.5])
    segments = fig.axes[0].collections[0].get_segments()
    assert [segment[0][1] for segment in segments] == [500, 0, 0, 500]
    assert legend_labels(fig) == ["exact probability × shots"]


def test_counts_chart_rejects_bad_input() -> None:
    with pytest.raises(ValueError, match="empty"):
        plots.plot_counts({})
    with pytest.raises(ValueError, match="needs 4 probabilities"):
        plots.plot_counts({"00": 1}, expected=[1.0])


def test_rounds_chart_highlights_the_current_round() -> None:
    fig = plots.plot_success_by_rounds([0.125, 0.781, 0.945, 0.330], current=2)
    assert bar_heights(fig) == [0.125, 0.781, 0.945, 0.330]
    assert bar_colours(fig).index(plots.ORANGE) == 2


def test_value_labels_are_dropped_when_there_are_too_many_bars() -> None:
    few = plots.plot_probabilities(grover_circuit(3, 1).final_state())
    many = plots.plot_probabilities(grover_circuit(4, 1).final_state())
    assert len(few.axes[0].texts) == 8
    assert len(many.axes[0].texts) == 0


def test_vertical_scale_is_fixed_so_steps_can_be_compared() -> None:
    for _, state in grover_circuit(3, 5).run_stages():
        assert plots.plot_amplitudes(state).axes[0].get_ylim() == (-1.08, 1.08)
        assert plots.plot_probabilities(state).axes[0].get_ylim() == (0, 1.08)


def test_figures_render_to_png() -> None:
    state = grover_circuit(3, 5).final_state()
    buffer = io.BytesIO()
    plots.plot_amplitudes(state, marked=5, show_mean=True, title="Amplitudes").savefig(buffer)
    assert buffer.getvalue().startswith(b"\x89PNG")
    assert probabilities(state)[5] > 0.9


def test_comparison_chart_draws_one_bar_group_per_run() -> None:
    fig = plots.plot_distributions(
        {"ideal": {"00": 500, "11": 500}, "noisy": {"00": 45, "01": 5, "10": 5, "11": 45}},
        expected=[0.5, 0, 0, 0.5],
    )
    np.testing.assert_allclose(bar_heights(fig), [0.5, 0, 0, 0.5, 0.45, 0.05, 0.05, 0.45])
    assert bar_colours(fig) == [plots.BLUE] * 4 + [plots.ORANGE] * 4
    assert legend_labels(fig) == ["exact", "ideal", "noisy"]


def test_comparison_chart_rejects_too_many_runs_or_bad_expectations() -> None:
    runs = {f"run {i}": {"0": 1} for i in range(5)}
    with pytest.raises(ValueError, match="1 to 4 runs"):
        plots.plot_distributions(runs)
    with pytest.raises(ValueError, match="needs 2 probabilities"):
        plots.plot_distributions({"a": {"0": 1}}, expected=[1.0])
