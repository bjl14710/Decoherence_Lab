"""Control-layer charts: each must show the data it is given and say it is simulated."""

import numpy as np

from decoherence_lab.control import plots


def test_rabi_chart_plots_the_curve_and_marks_the_pi_pulse() -> None:
    amplitudes = np.linspace(0, 1, 11)
    p1 = np.sin(amplitudes * np.pi / 2) ** 2
    fig = plots.plot_rabi(amplitudes, p1, pi_amplitude=0.5)
    ax = fig.axes[0]
    np.testing.assert_allclose(ax.lines[0].get_ydata(), p1)
    assert "simulated" in ax.get_title(loc="left")
    assert any("π pulse: 0.500" in text.get_text() for text in ax.texts)


def test_iq_blob_chart_has_both_states_and_the_threshold() -> None:
    rng = np.random.default_rng(0)
    i_0, q_0, i_1, q_1 = rng.normal(size=(4, 50))
    fig = plots.plot_iq_blobs(i_0, q_0, i_1 + 5, q_1, threshold=2.5)
    ax = fig.axes[0]
    assert [len(c.get_offsets()) for c in ax.collections] == [50, 50]
    np.testing.assert_allclose(ax.collections[1].get_offsets()[:, 0], i_1 + 5)
    labels = [text.get_text() for text in ax.get_legend().get_texts()]
    assert labels == ["prepared |0⟩", "prepared |1⟩", "threshold"]
    assert "simulated" in ax.get_title(loc="left")


def test_fidelity_chart_draws_one_labelled_line_per_scenario() -> None:
    windows = [100, 200, 400]
    fig = plots.plot_fidelity_vs_window(
        windows, {"noise only": [0.9, 0.99, 1.0], "with T1": [0.9, 0.98, 0.97]}
    )
    ax = fig.axes[0]
    assert [list(line.get_ydata()) for line in ax.lines] == [[0.9, 0.99, 1.0], [0.9, 0.98, 0.97]]
    assert [text.get_text() for text in ax.texts] == ["noise only", "with T1"]
    assert "simulated" in ax.get_title(loc="left")
