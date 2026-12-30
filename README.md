# qft-estimate

`qft-estimate` builds small logical circuits and reports their logical resource counts. Phase 1 does not model error correction, routing, physical execution, or runtime feasibility. Hardware profiles are descriptive inputs; the reported counts remain logical.

## Install and run

```powershell
python -m pip install -e ".[test]"
qft-est analyze --workload ising --qubits 12 --steps 5 --eps 1e-6 --profile profiles/superconducting.toml --out results/
qft-est analyze --workload qft --qubits 8 --eps 1e-6 --profile profiles/trapped_ion.toml --out results/
```

The CLI also supports `--workload ghz`. Each run writes a JSON resource record and a Markdown summary in the output directory.

## Resource model

The circuit IR in `ir.py` provides validated gate operations, circuit width, and dependency-layer depth. Builders in `workloads.py` produce Ising Trotter, QFT, and GHZ circuits. `accounting.py` returns a typed `LogicalResources` value with gate categories and an estimated synthesis cost for each rotation. The synthesis estimate uses `ceil(3 log2(1/eps) + 10)` T gates per rotation; it is a planning approximation, not a synthesis guarantee.

T and Tdg operations count as exact T gates. RX and RZ operations are counted separately as rotations and contribute to the estimated T count. The profile loader validates physical error probability and timing fields, but Phase 1 does not apply them to logical counts.

## Roadmap

1. Logical circuit generation and resource accounting.
2. Error-correction models that consume `LogicalResources` and hardware profile inputs to estimate encoded resources.
3. Factory, routing, and cycle-time models for execution cost estimates.
4. Workload comparisons, calibration, and reproducible benchmark reports.
