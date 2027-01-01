# qft-estimate

`qft-estimate` builds small logical circuits and reports logical resources. The `analyze` command reports Phase 1 logical counts; the `qec` command applies a surface-code planning model to those counts and the selected hardware profile.

## Install and run

```powershell
python -m pip install -e ".[test]"
qft-est analyze --workload ising --qubits 12 --steps 5 --eps 1e-6 --profile profiles/superconducting.toml --out results/
qft-est analyze --workload qft --qubits 8 --eps 1e-6 --profile profiles/trapped_ion.toml --out results/
qft-est qec --workload ising --qubits 12 --steps 5 --profile profiles/superconducting.toml --error-budget 1e-6 --out results/
```

The CLI also supports `--workload ghz`. Each run writes JSON and Markdown reports in the output directory. QEC reports use a `_qec` suffix, and accept `--threshold`, `--max-distance`, and optional `--decoder-latency-us` inputs.

## Resource model

The circuit IR in `ir.py` provides validated gate operations, circuit width, and dependency-layer depth. Builders in `workloads.py` produce Ising Trotter, QFT, and GHZ circuits. `accounting.py` returns a typed `LogicalResources` value with gate categories and an estimated synthesis cost for each rotation. The synthesis estimate uses `ceil(3 log2(1/eps) + 10)` T gates per rotation; it is a planning approximation, not a synthesis guarantee.

T and Tdg operations count as exact T gates. RX and RZ operations are counted separately as rotations and contribute to the estimated T count. The profile loader validates physical error probability and timing fields. Phase 1 does not apply these values to logical counts.

## Phase 2 model

The QEC estimate selects an odd surface-code distance against a total logical-error budget. A physical error rate at or above the configured threshold, or a budget not met by `--max-distance`, is rejected explicitly. The estimate includes data, syndrome, routing, and magic-state factory qubits; logical cycles; runtime; and an optional decoder-versus-cycle timing check.

The surface-code logical-error expression, routing-patch count, 15-patch factory footprint, factory output cadence, and depth-to-cycle conversion are planning assumptions recorded in each report. These estimates are comparative inputs, not hardware guarantees. The exported `SpaceTimeEstimate` is the typed result for downstream analysis.
