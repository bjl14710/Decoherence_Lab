"""Import Qiskit safely from a program that runs its work on short-lived threads.

Observed with Qiskit 2.5.0 and 2.6.3 on Python 3.13 (not on 3.11, and not with
Qiskit 2.4.0): if Qiskit is imported for the first time on a thread that later
exits, the next ``QuantumCircuit()`` created on any other thread crashes the
whole process with a segmentation fault. Streamlit runs every rerun of a
script on a fresh thread, so the app hits this on its second rerun.

Importing Qiskit first on the main thread, or on a thread that never exits,
avoids the crash. :func:`import_qiskit_safely` does the latter. Ordinary
scripts, the tests and the command line import Qiskit on the main thread and
do not need it.
"""

from __future__ import annotations

import sys
import threading

_lock = threading.Lock()


def import_qiskit_safely() -> None:
    """Import Qiskit on a background thread that lives as long as the process.

    Call this before anything else imports Qiskit. It does nothing if Qiskit
    is already imported, so it is cheap to call on every rerun.
    """
    with _lock:
        if "qiskit" in sys.modules:
            return
        finished = threading.Event()
        errors: list[BaseException] = []

        def import_then_wait_forever() -> None:
            try:
                import qiskit  # noqa: F401
            except BaseException as error:
                errors.append(error)
            finally:
                finished.set()
            threading.Event().wait()

        threading.Thread(target=import_then_wait_forever, name="qiskit-import", daemon=True).start()
        finished.wait()
        if errors:
            raise errors[0]
