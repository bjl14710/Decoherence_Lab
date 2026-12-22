"""The safe-import helper must let Qiskit be used from successive short-lived threads."""

import subprocess
import sys
import textwrap

from decoherence_lab.qiskit_import import import_qiskit_safely


def test_qiskit_works_on_later_threads_after_a_safe_import() -> None:
    """Imitate Streamlit: every "rerun" is a new thread, and the first one imports Qiskit.

    Without the helper this exact sequence crashed the interpreter on
    Python 3.13 with Qiskit 2.6.3. It runs in a fresh process so that Qiskit
    is definitely not imported yet.
    """
    script = textwrap.dedent(
        """
        import threading
        from decoherence_lab.qiskit_import import import_qiskit_safely

        def rerun():
            import_qiskit_safely()
            from qiskit import QuantumCircuit
            QuantumCircuit(2).h(0)

        for _ in range(3):
            thread = threading.Thread(target=rerun)
            thread.start()
            thread.join()
        print("survived")
        """
    )
    result = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "survived"


def test_safe_import_does_nothing_when_qiskit_is_already_imported() -> None:
    import threading

    import qiskit  # noqa: F401

    before = threading.active_count()
    import_qiskit_safely()
    assert threading.active_count() == before
