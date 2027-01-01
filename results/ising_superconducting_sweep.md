# ising sensitivity sweep

Profile: **superconducting**. Points are ordered by qubit_count, physical_error_rate, logical_error_budget, eps (ascending).

| Qubits | Physical error rate | Logical error budget | Synthesis epsilon | Estimated T count | Crossover regime | Classical regime | QPU runtime (seconds) |
| ---: | ---: | ---: | ---: | ---: | --- | --- | ---: |
| 8 | 0.0005 | 1e-08 | 1e-09 | 7500 | classical_feasible | exact_dense | 0.00105 |
| 8 | 0.0005 | 1e-08 | 1e-06 | 5250 | classical_feasible | exact_dense | 0.00105 |
| 8 | 0.0005 | 1e-06 | 1e-09 | 7500 | classical_feasible | exact_dense | 0.00095 |
| 8 | 0.0005 | 1e-06 | 1e-06 | 5250 | classical_feasible | exact_dense | 0.00095 |
| 8 | 0.001 | 1e-08 | 1e-09 | 7500 | classical_feasible | exact_dense | 0.00145 |
| 8 | 0.001 | 1e-08 | 1e-06 | 5250 | classical_feasible | exact_dense | 0.00145 |
| 8 | 0.001 | 1e-06 | 1e-09 | 7500 | classical_feasible | exact_dense | 0.00125 |
| 8 | 0.001 | 1e-06 | 1e-06 | 5250 | classical_feasible | exact_dense | 0.00115 |
| 12 | 0.0005 | 1e-08 | 1e-09 | 11500 | qpu_faster_or_smaller_memory | exact_dense | 0.001302 |
| 12 | 0.0005 | 1e-08 | 1e-06 | 8050 | qpu_faster_or_smaller_memory | exact_dense | 0.001302 |
| 12 | 0.0005 | 1e-06 | 1e-09 | 11500 | qpu_faster_or_smaller_memory | exact_dense | 0.001178 |
| 12 | 0.0005 | 1e-06 | 1e-06 | 8050 | qpu_faster_or_smaller_memory | exact_dense | 0.001178 |
| 12 | 0.001 | 1e-08 | 1e-09 | 11500 | qpu_faster_or_smaller_memory | exact_dense | 0.001798 |
| 12 | 0.001 | 1e-08 | 1e-06 | 8050 | qpu_faster_or_smaller_memory | exact_dense | 0.001798 |
| 12 | 0.001 | 1e-06 | 1e-09 | 11500 | qpu_faster_or_smaller_memory | exact_dense | 0.00155 |
| 12 | 0.001 | 1e-06 | 1e-06 | 8050 | qpu_faster_or_smaller_memory | exact_dense | 0.00155 |
