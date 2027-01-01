# ising classical/QPU comparison

| Metric | Value |
| --- | ---: |
| Hardware profile | superconducting |
| Physical error rate | 0.001 |
| Logical error budget | 1e-06 |
| Synthesis epsilon | 1e-06 |
| Logical qubits | 12 |
| Estimated T count | 8050 |
| Crossover regime | qpu_faster_or_smaller_memory |
| Classification basis | The QPU runtime estimate is lower than the fastest feasible exact classical estimate. |
| Classical regime | exact_dense |
| Classical memory limit (bytes) | 17179869184 |
| Classical runtime limit (seconds) | 3600.0 |
| Complex operations per second | 1000000000.0 |
| Dense statevector memory (bytes) | 65536 |
| Dense statevector runtime (seconds) | 0.0073728 |
| Dense statevector feasible | True |
| MPS bond dimension | 64 |
| MPS exact | True |
| MPS runtime (seconds) | 0.4632576 |
| MPS feasible | True |
| QPU runtime (seconds) | 0.00155 |
| QPU physical qubits | 12196485 |
| QPU feasible | True |
| QPU surface-code distance | 25 |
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
