# ising QEC estimate

| Metric | Value |
| --- | ---: |
| Hardware profile | superconducting |
| Physical error rate | 0.001 |
| Logical qubits | 12 |
| Surface-code distance | 25 |
| Encoded patches | 9765 |
| Estimated total logical error | 1.5135748854545507e-07 |
| Target logical error budget | 1e-06 |
| Data qubits | 7500 |
| Syndrome ancilla qubits | 7488 |
| Routing ancilla qubits | 3747 |
| Magic-state factories | 650 |
| Magic-state factory qubits | 12177750 |
| Total physical qubits | 12196485 |
| Logical cycles | 1550 |
| Estimated runtime (seconds) | 0.00155 |
| Cycle time (seconds) | 1e-06 |
| Estimated T count | 8050 |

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
