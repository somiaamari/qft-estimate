# qft QEC estimate

| Metric | Value |
| --- | ---: |
| Hardware profile | trapped_ion |
| Physical error rate | 0.0005 |
| Logical qubits | 8 |
| Surface-code distance | 19 |
| Encoded patches | 7750 |
| Estimated total logical error | 8.19653286720927e-08 |
| Target logical error budget | 1e-06 |
| Data qubits | 2888 |
| Syndrome ancilla qubits | 2880 |
| Routing ancilla qubits | 1442 |
| Magic-state factories | 516 |
| Magic-state factory qubits | 5580540 |
| Total physical qubits | 5587750 |
| Logical cycles | 1083 |
| Estimated runtime (seconds) | 0.05415 |
| Cycle time (seconds) | 4.9999999999999996e-05 |
| Estimated T count | 5880 |

## Assumptions

- Per-patch logical error per round is approximated as 0.1 * (p_phy / threshold)^((d + 1) / 2).
- Each logical patch uses d^2 data qubits and d^2 - 1 syndrome ancillas.
- Routing reserves one encoded patch per four workload logical qubits.
- Each magic-state factory uses 15 encoded patches and outputs one state every 5d code rounds.
- Factory count matches aggregate estimated T-state throughput; states are assumed prewarmed.
- Each logical circuit-depth layer is estimated to require d code rounds.
- Runtime is logical_cycles multiplied by the profile syndrome-cycle time.

## Warnings

- The 15-patch factory footprint is a throughput proxy; distillation output error is not independently modeled.
