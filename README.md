# qft-estimate

`qft-estimate` builds logical circuits and reports resource estimates. `analyze` reports Phase 1 logical counts, `qec` applies the Phase 2 surface-code planning model, and `compare`/`sweep` add Phase 3 classical simulation comparisons and crossover analysis.

## Install and run

```powershell
python -m pip install -e ".[test]"
qft-est analyze --workload ising --qubits 12 --steps 5 --eps 1e-6 --profile profiles/superconducting.toml --out results/
qft-est analyze --workload qft --qubits 8 --eps 1e-6 --profile profiles/trapped_ion.toml --out results/
qft-est qec --workload ising --qubits 12 --steps 5 --profile profiles/superconducting.toml --error-budget 1e-6 --out results/
qft-est compare --workload ising --qubits 12 --steps 5 --eps 1e-6 --profile profiles/superconducting.toml --out results/
qft-est sweep --workload qft --qubit-values 6 8 10 --p-phy-values 0.0005 0.001 --error-budget-values 1e-6 1e-9 --eps-values 1e-6 1e-9 --profile profiles/trapped_ion.toml --out results/
```

All commands support `--workload ghz`. Each run writes JSON and Markdown reports in the output directory; QEC, comparison, and sweep reports use `_qec`, `_compare`, and `_sweep` suffixes. QEC accepts `--threshold`, `--max-distance`, and optional `--decoder-latency-us`. `compare` and `sweep` also accept `--classical-memory-gib`, `--classical-runtime-seconds`, `--complex-ops-per-second`, `--mps-max-bond-dimension`, `--max-qpu-physical-qubits`, and `--qpu-runtime-limit-seconds`. `sweep` accepts `--qubit-values`, `--p-phy-values`, `--error-budget-values`, and `--eps-values`; omitted values use `--qubits` (default 8), the profile's `p_phy`, `--error-budget`, and `--eps`.

## Resource model

The circuit IR in `ir.py` provides validated gate operations, circuit width, and dependency-layer depth. Builders in `workloads.py` produce Ising Trotter, QFT, and GHZ circuits. `accounting.py` returns a typed `LogicalResources` value with gate categories and an estimated synthesis cost for each rotation. The synthesis estimate uses `ceil(3 log2(1/eps) + 10)` T gates per rotation; it is a planning approximation, not a synthesis guarantee.

T and Tdg operations count as exact T gates. RX and RZ operations are counted separately as rotations and contribute to the estimated T count. The profile loader validates physical error probability and timing fields. Phase 1 does not apply these values to logical counts.

## Phase 2 model

The QEC estimate selects an odd surface-code distance against a total logical-error budget. A physical error rate at or above the configured threshold, or a budget not met by `--max-distance`, is rejected explicitly. The estimate includes data, syndrome, routing, and magic-state factory qubits; logical cycles; runtime; and an optional decoder-versus-cycle timing check.

The surface-code logical-error expression, routing-patch count, 15-patch factory footprint, factory output cadence, and depth-to-cycle conversion are planning assumptions recorded in each report. These estimates are comparative inputs, not hardware guarantees. The exported `SpaceTimeEstimate` is the typed result for downstream analysis.

## Phase 3 comparison model

The classical comparator reports dense complex128 statevector memory and operation-count-based runtime, plus an MPS planning estimate at the configured bond-dimension cap. A cap below the maximum general-state bond dimension is marked approximate; the report does not imply a workload-specific accuracy guarantee. Sparse exact simulation is not estimated without sparsity metadata. Memory, sustained classical throughput, runtime, QPU qubit, and QPU runtime limits are explicit assumptions, and infeasible estimates do not invent runtimes.

`compare` classifies one workload point; `sweep` deterministically orders the requested qubit counts, physical error rates, QEC error budgets, and synthesis tolerances. JSON retains each point's estimates, assumptions, and regime so downstream Phase 4 analysis can consume the structured data without parsing Markdown. These are planning comparisons, not measured speedups or hardware guarantees.
