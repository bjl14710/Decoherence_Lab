# Real-hardware results

One JSON file per job that was run on a **real IBM quantum device**. These
files are the project's evidence, so they are committed to git.

**There are no runs here yet.** The runner and its tests exist, but nobody has
spent device time. Until a file appears in this directory, nothing in this
repository comes from real hardware.

To add the first one, see
[note 5](../docs/learning/05-running-on-real-hardware.md).

## What is in a file

| Field | Meaning |
|---|---|
| `source` | `"real hardware"`. Local rehearsals are never saved here by default. |
| `status` | `"submitted"` while the job is queued or running, then `"done"` |
| `backend`, `date`, `job_id` | which device, when it was submitted (UTC), and IBM's job ID |
| `shots`, `counts` | how many times the circuit ran, and how often each bitstring came back |
| `circuit` | which circuit, with its settings: enough to rebuild it exactly |
| `depth`, `two_qubit_gates` | the size of the circuit as actually executed, after transpiling |
| `seed_transpiler`, `versions` | what is needed to reproduce the transpiled circuit |
| `qpu_seconds` | the device time IBM billed for the job |

The files are written by `decoherence-lab run --confirm` and read by section 6
of the app. Do not edit them by hand.
