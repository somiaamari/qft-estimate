# qft classical/QPU comparison

| Metric | Value |
| --- | ---: |
| Hardware profile | trapped_ion |
| Physical error rate | 0.0005 |
| Logical error budget | 1e-06 |
| Synthesis epsilon | 1e-06 |
| Logical qubits | 8 |
| Estimated T count | 5880 |
| Crossover regime | classical_feasible |
| Classification basis | An exact classical model is feasible and is no slower than the QPU estimate, or the QPU estimate is infeasible. |
| Classical regime | exact_dense |
| Classical memory limit (bytes) | 17179869184 |
| Classical runtime limit (seconds) | 3600.0 |
| Complex operations per second | 1000000000.0 |
| Dense statevector memory (bytes) | 4096 |
| Dense statevector runtime (seconds) | 0.00032768 |
| Dense statevector feasible | True |
| MPS bond dimension | 16 |
| MPS exact | True |
| MPS runtime (seconds) | 0.004550656 |
| MPS feasible | True |
| QPU runtime (seconds) | 0.05415 |
| QPU physical qubits | 5587750 |
| QPU feasible | True |
| QPU surface-code distance | 19 |
| Sparse exact estimate | Not estimated: sparsity and state-structure metadata are unavailable. |

## Assumptions

- Dense statevectors use 16 bytes per complex128 amplitude and 8 complex operations per gate per amplitude.
- Dense runtime divides the operation estimate by the configured sustained complex-operations-per-second rate.
- MPS memory uses 16 * n * chi^2 bytes; MPS operation counts use 4 * one-qubit-gates * chi^2 plus 16 * two-qubit-gates * chi^3.
- MPS operation counts omit gate-routing and truncation overhead and are planning proxies.
- A general n-qubit pure state has maximum contiguous MPS bond dimension 2^floor(n/2); a lower cap is approximate.
- Sparse exact simulation is not estimated without workload sparsity metadata.
- Each logical circuit-depth layer is estimated to require d code rounds.
- Runtime is logical_cycles multiplied by the profile syndrome-cycle time.

## Warnings

- None.
