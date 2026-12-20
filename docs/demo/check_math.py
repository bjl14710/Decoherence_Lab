"""Compare three independent answers for Grover's success probability."""

import math

from qiskit.quantum_info import Statevector

from decoherence_lab.grover import grover_circuit, optimal_iterations
from decoherence_lab.qiskit_bridge import to_qiskit
from decoherence_lab.statevector import probabilities

print("qubits  rounds  formula    this simulator  Qiskit")
for n in (2, 3, 4, 5):
    marked = (1 << n) - 3  # an arbitrary marked item
    rounds = optimal_iterations(n)
    theta = math.asin(1 / math.sqrt(2**n))
    formula = math.sin((2 * rounds + 1) * theta) ** 2
    circuit = grover_circuit(n, marked)
    ours = probabilities(circuit.final_state())[marked]
    qiskit = Statevector(to_qiskit(circuit)).probabilities()[marked]
    print(f"{n:>6}  {rounds:>6}  {formula:.7f}  {ours:.7f}       {qiskit:.7f}")
