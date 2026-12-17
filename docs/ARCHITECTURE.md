# Architecture

```
models.py        Bus / Branch / Network dataclasses + validation,
                 connectivity, copy-on-transform helpers
ybus.py          pi-model Ybus with tap ratio + phase shift
injections.py    S = V·conj(Ybus·V), specified powers, flat start,
                 mismatch vector, equation masks
newton.py        Newton-Raphson polar, analytic Jacobian (H/N/M/L)
gauss_seidel.py  Gauss-Seidel sweeps, PV rescaling, acceleration
fast_decoupled.py  BX fast-decoupled, constant B' / B''
solvers.py       name/alias dispatch
results.py       LoadFlowResult: solved voltages -> generation, losses
flows.py         branch P/Q both ends, currents, losses, loading %
violations.py    voltage band / overload / Q-limit checks
contingency.py   N-1 screening with islanding detection + ranking
scenarios.py     ieee9, ieee9-stressed, three-bus, radial-feeder
validation.py    IEEE 9-bus vs published table
metrics.py       headline metrics (single source for README numbers)
report.py        Markdown / CSV / JSON reports
plots.py         one-line diagram, voltage profile, loading,
                 convergence, contingency charts, README preview
io_utils.py      network JSON import/export
cli.py           solve / contingency / validate / scenarios / export
```

Design rules:

- **Solvers share one contract**: `solve(network, method) ->
  LoadFlowResult` with convergence flag, iteration count and the full
  mismatch history (flat start included), so convergence behaviour is
  comparable across methods.
- **Networks are never mutated by analysis**: load scaling and branch
  outages return deep copies; contingency screening leaves the base
  case untouched (tested).
- **Units at the boundary, per-unit inside**: MW/MVAr/degrees in the
  model and reports; pu/radians in the solvers; `base_mva` converts.
- **No hidden state**: every figure and report is a pure function of a
  `LoadFlowResult`, so README numbers regenerate from one script.
