# 1. Qubits, gates and the state vector

*Added with the from-scratch simulator. Code: [`gates.py`](../../src/decoherence_lab/gates.py),
[`statevector.py`](../../src/decoherence_lab/statevector.py),
[`circuit.py`](../../src/decoherence_lab/circuit.py).*

Everything in this note is ordinary linear algebra on small arrays of complex
numbers. The numbers shown were produced by this repository's simulator; the
last section shows how to reproduce them.

## A qubit is a list of two complex numbers

A classical bit is 0 or 1. A **qubit** is described by two complex numbers,
called **amplitudes**, one for "0" and one for "1":

```
state = [a0, a1]
```

You never see the amplitudes directly. When you **measure** the qubit you get
a plain 0 or 1, and the amplitudes only set the odds:

- chance of reading 0 = |a0|²
- chance of reading 1 = |a1|²

The two chances must add up to 1, so |a0|² + |a1|² = 1. A state that obeys
this is called **normalized**.

Two states get their own names:

| Name | Vector | Meaning |
|------|--------|---------|
| \|0⟩ | `[1, 0]` | always reads 0 |
| \|1⟩ | `[0, 1]` | always reads 1 |

The `|…⟩` brackets are just a label for a vector. A state such as
`[0.6, 0.8i]` reads 0 with chance 0.36 and 1 with chance 0.64. Being "partly
0 and partly 1" like this is called **superposition**.

## A gate is a matrix

A **gate** changes the state by multiplying it by a matrix. Two examples:

```
X = [0 1]        H = 1/√2 · [1  1]
    [1 0]                   [1 -1]
```

**X** swaps the two amplitudes, so it is the quantum NOT:

```
X · [1, 0] = [0, 1]          |0⟩ becomes |1⟩
```

**H** (Hadamard) turns a definite state into an even mix. With 1/√2 ≈ 0.7071:

```
H · [1, 0] = [0.7071, 0.7071]        chance of 0 = 0.7071² = 0.5
```

Apply H a second time and you are back where you started:

```
H · [0.7071, 0.7071] = 0.7071 · [0.7071 + 0.7071, 0.7071 − 0.7071] = [1, 0]
```

That minus sign is the important part. The two contributions to "1" had
opposite signs and cancelled. This cancelling is called **interference**, and
it is the reason amplitudes are not simply probabilities: probabilities can
only add up, amplitudes can also cancel. Grover's search (note 3) is built on
exactly this.

A matrix has to keep the total probability at 1 to be a legal gate. Matrices
with that property are called **unitary**. The test suite checks it for every
gate in `gates.py`.

## Several qubits: one amplitude per bitstring

Two qubits have four possible readings: 00, 01, 10, 11. So the state is a
list of **four** amplitudes. Three qubits need eight, and n qubits need 2ⁿ.
This list is the **state vector**.

### Which amplitude belongs to which bitstring

This project uses the same rule as Qiskit, called **little-endian**:

> **Qubit 0 is the least significant bit.** In a bitstring it is the
> rightmost character.

For three qubits:

| Index | Bitstring | qubit 2 | qubit 1 | qubit 0 |
|-------|-----------|---------|---------|---------|
| 0 | `000` | 0 | 0 | 0 |
| 1 | `001` | 0 | 0 | **1** |
| 2 | `010` | 0 | **1** | 0 |
| 3 | `011` | 0 | 1 | 1 |
| 4 | `100` | **1** | 0 | 0 |
| 5 | `101` | 1 | 0 | 1 |
| 6 | `110` | 1 | 1 | 0 |
| 7 | `111` | 1 | 1 | 1 |

It is the same as reading a register: bit 0 is on the right. So applying X to
qubit 0 of `|000⟩` puts the amplitude at index 1, and applying it to qubit 2
puts it at index 4:

```
X on qubit 0:  [0, 1, 0, 0, 0, 0, 0, 0]     → "001"
X on qubit 2:  [0, 0, 0, 0, 1, 0, 0, 0]     → "100"
```

**Warning for when you read a textbook.** Most textbooks use the opposite
rule: qubit 0 is the *leftmost* character. Neither is wrong, but mixing them
silently scrambles results. This project picks Qiskit's rule everywhere
because every cross-check and every real-hardware result arrives in that
order.

### Combining qubits: the tensor product

If qubit 0 is in state `[a0, a1]` and qubit 1 is in state `[b0, b1]`, the
two-qubit state multiplies every pairing:

```
index 0 ("00") = b0 · a0
index 1 ("01") = b0 · a1
index 2 ("10") = b1 · a0
index 3 ("11") = b1 · a1
```

This is the **tensor product** (NumPy calls it `np.kron`). Note the order:
the higher qubit is the left factor, `np.kron(qubit_1, qubit_0)`.

Example: qubit 0 in the even mix `[0.7071, 0.7071]`, qubit 1 in `[1, 0]`:

```
[1·0.7071, 1·0.7071, 0·0.7071, 0·0.7071] = [0.7071, 0.7071, 0, 0]
```

## A two-qubit gate, and entanglement

**CNOT** takes a *control* qubit and a *target* qubit, and flips the target
only when the control is 1. In vector terms it swaps two amplitudes. With
control = qubit 0 and target = qubit 1, it swaps index 1 (`01`: control is
1, target is 0) with index 3 (`11`).

Start from `|00⟩`, apply H to qubit 0, then CNOT. This is the simulator's
recorded trace:

| Step | 00 | 01 | 10 | 11 |
|------|----|----|----|----|
| start | 1 | 0 | 0 | 0 |
| H on qubit 0 | 0.7071 | 0.7071 | 0 | 0 |
| CNOT (control 0, target 1) | 0.7071 | 0 | 0 | 0.7071 |

The result is the **Bell state**. Measure it and you get `00` half the time
and `11` half the time, and never `01` or `10`. Each qubit on its own looks
like a coin flip, yet the two always agree.

Try to write `[0.7071, 0, 0, 0.7071]` as a tensor product of two one-qubit
states. You need `b0·a1 = 0` and `b1·a0 = 0`, but also `b0·a0 ≠ 0` and
`b1·a1 ≠ 0`. That is impossible. A state that cannot be split into one state
per qubit is called **entangled**. It is the reason you must store all 2ⁿ
amplitudes instead of 2 per qubit.

## Why memory doubles with every qubit

Each amplitude is a `complex128`: 16 bytes. Each extra qubit doubles the
number of amplitudes.

| Qubits | Amplitudes | Memory |
|--------|-----------|--------|
| 3 | 8 | 128 bytes |
| 10 | 1,024 | 16 KiB |
| 20 | 1,048,576 | 16 MiB |
| 30 | 1,073,741,824 | 16 GiB |
| 40 | about 1.1 × 10¹² | 16 TiB |
| 50 | about 1.1 × 10¹⁵ | 16 PiB |

A laptop runs out around 30 qubits. That wall is the whole reason quantum
hardware is interesting: a real device with 50 qubits holds a state no
ordinary computer can write down.

## How the simulator applies a gate without a giant matrix

The textbook way to apply H to qubit 1 of 3 is to build an 8 × 8 matrix,
`I ⊗ H ⊗ I`, and multiply. For n qubits that matrix has 4ⁿ entries. At 20
qubits it would need 16 TiB just to hold the gate.

`apply_gate` avoids it:

1. View the length-2ⁿ vector as an n-dimensional array of shape
   `(2, 2, …, 2)`, one axis per qubit. This is a `reshape`: no data moves.
2. Multiply the small 2 × 2 gate along only the axis of the target qubit
   (`np.tensordot`).
3. Put the axes back in order and flatten.

One detail: `reshape` puts the *most* significant bit on axis 0, so qubit `q`
lives on axis `n − 1 − q`.

The work is now proportional to 2ⁿ, the size of the state, not 4ⁿ. A test
checks that this shortcut gives exactly the same answer as the full
`np.kron` matrix.

## Measuring: shots

Running a circuit once on real hardware gives one bitstring. To estimate the
probabilities you repeat the whole circuit many times. Each repetition is a
**shot**.

`sample(state, shots, seed)` imitates this by drawing from the probabilities
with a seeded random generator. For the Bell state, 1000 shots with seed 1
gave:

```
{'00': 493, '11': 507}
```

Not exactly 500/500, and it should not be. This is **shot noise**: the
ordinary scatter of any coin-flip experiment, about √(1000 · ½ · ½) ≈ 16
counts here. It is present even on a perfect quantum computer. Later notes
separate it from hardware noise, which is the interesting kind.

## How we know the simulator is right

- Every gate matrix is unitary, and equals Qiskit's matrix for the same gate.
- H·H = I; T·T = S; S·S = Z.
- Bell and GHZ states have the expected probabilities.
- 50 random circuits on 1 to 5 qubits, 30 gates each, give the same final
  state vector as `qiskit.quantum_info.Statevector`.

The simulator itself imports only NumPy. A test fails if it ever imports
Qiskit.

## Reproduce the numbers in this note

```bash
uv run python -c "
from decoherence_lab.circuit import Circuit
from decoherence_lab.statevector import sample
bell = Circuit(2).h(0).cx(0, 1)
for state in bell.run():
    print(state.real.round(4))
print(sample(bell.final_state(), shots=1000, seed=1))
"
```

## Words introduced here

| Word | Meaning |
|------|---------|
| amplitude | a complex number attached to one bitstring; its squared size is the chance of measuring that bitstring |
| state vector | the full list of 2ⁿ amplitudes |
| superposition | a state with more than one non-zero amplitude |
| gate | a unitary matrix applied to the state |
| unitary | a matrix that keeps total probability at 1 |
| interference | amplitudes adding up or cancelling |
| tensor product | the rule for combining the states of separate qubits |
| entangled | a state that cannot be split into one state per qubit |
| shot | one run of a circuit ending in a measurement |
| little-endian | qubit 0 is the least significant (rightmost) bit |
