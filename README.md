# power-grid-loadflow

**AC load-flow (power-flow) analysis for small transmission networks, built from first principles in Python + NumPy** — Newton-Raphson in polar coordinates with an analytic Jacobian, a Gauss-Seidel baseline, and a fast-decoupled (BX) solver, plus branch flows, losses, voltage/loading limit checks, and N-1 contingency screening. The headline case is the IEEE 9-bus (WSCC) system, validated bus-by-bus against the published solution table.

Built by [Muhammad Rivaldy Pratama](https://github.com/LlvallVeiz) (LlvallVeiz).

![Preview](assets/preview.png)

*Preview generated from an actual run (`scripts/make_preview.py`): IEEE 9-bus one-line diagram with solved voltages and branch MW flows (left), bus voltage magnitudes and angles (right).*

## Headline result (verified run)

```
IEEE 9-bus (WSCC) | newton-raphson | converged in 4 iterations | mismatch 1.66e-14 pu | load 315.0 MW | slack 71.64 MW | losses 4.64 MW (1.47% of load) | V 0.9956-1.0400 pu | max loading 65.3% on branch 2-7
```

- Slack bus supplies **71.64 MW / 27.05 MVAr**; PV generators dispatch 163 MW and 85 MW; total losses **4.64 MW** (1.47% of the 315 MW load).
- All bus voltages sit inside 0.95–1.05 pu (lowest: bus 5 at 0.9956 pu); no limit violations in the base case.
- Solver comparison on the same network, same 1e-10 pu tolerance: **Newton-Raphson 4 iterations, fast-decoupled 8, Gauss-Seidel 252** — all three agree on the solved voltages.
- Validation vs the published IEEE 9-bus table: max voltage error **0.00037 pu**, max angle error **0.035°**, max generation error **0.046 MW/MVAr** (tolerances set just above the table's printed rounding; see `docs/VALIDATION.md`).
- N-1 screening: losing any generator step-up transformer islands that generator; the worst survivable outage is branch **4-5**, which drags bus 5 down to **0.8388 pu**. Outages 5-7 (0.9380 pu) and 4-6 (0.9418 pu) also breach the 0.95 pu floor.

## Skills demonstrated

Power-system analysis · AC load flow · Newton-Raphson method · Gauss-Seidel iteration · fast-decoupled power flow · per-unit system · bus admittance matrix (Ybus) · slack/PV/PQ bus modelling · pi-model branches with tap-changing transformers · branch flows & I²r losses · voltage and thermal limit checking · N-1 contingency screening · numerical validation against published benchmarks · Python · NumPy · Matplotlib · CLI design · unit testing

## What it does

- **Network model** — slack/PV/PQ buses, pi-model branches (`r`, `x`, total charging `b`, off-nominal tap ratio, phase shift, MVA rating), bus shunts, JSON import/export.
- **Three solvers from scratch** (no power-system library): Newton-Raphson polar with analytic Jacobian (finite-difference tested), Gauss-Seidel with optional acceleration, fast-decoupled BX with constant B′/B″ matrices.
- **Solved-state analysis** — per-bus voltage/angle/generation, per-branch P/Q at both ends, currents, losses, loading % of rating.
- **Limit checks** — voltage band, branch overload, generator reactive-power limits (reported, not enforced by PV→PQ switching).
- **N-1 contingency screening** — every single-branch outage re-solved and ranked, with islanding detected instead of silently diverging.
- **Reports & figures** — Markdown/CSV/JSON reports, one-line diagram, voltage profile, branch loading, solver-convergence and contingency charts, all generated from real runs.
- **Scenarios** — IEEE 9-bus (WSCC), IEEE 9-bus at 1.25× load, a hand-checkable three-bus triangle with a tapped transformer, and a radial feeder showing voltage sag.

## Quick start

```bash
pip install -r requirements.txt

# Solve the IEEE 9-bus case and print the report
PYTHONPATH=src python3 -m power_grid_loadflow solve --scenario ieee9

# Compare solvers / screen contingencies / validate against literature
PYTHONPATH=src python3 -m power_grid_loadflow solve --scenario ieee9 --method gauss-seidel
PYTHONPATH=src python3 -m power_grid_loadflow contingency --scenario ieee9
PYTHONPATH=src python3 -m power_grid_loadflow validate

# Your own network from JSON, report + preview to files
PYTHONPATH=src python3 -m power_grid_loadflow export --scenario ieee9 --output my-case.json
PYTHONPATH=src python3 -m power_grid_loadflow solve --input my-case.json --output report.md --preview preview.png

# Regenerate every example output, then run the test suite
python3 examples/run_examples.py
python3 scripts/run_tests.py
```

Library use:

```python
from power_grid_loadflow import ieee9, solve, branch_flows, check_violations, run_n_minus_1

result = solve(ieee9(), "newton-raphson")
print(result.total_losses_mw, result.min_voltage_pu)   # 4.641... 0.9956...
print(check_violations(result))                        # []
print(run_n_minus_1(ieee9())[0].outaged_branch)        # worst outage first
```

## IEEE 9-bus solved state (Newton-Raphson)

| Bus | Type | V (pu) | Angle (°) | Pg (MW) | Qg (MVAr) | Pd (MW) | Qd (MVAr) |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | slack | 1.0400 | 0.00 | 71.64 | 27.05 | 0 | 0 |
| 2 | PV | 1.0250 | 9.28 | 163.00 | 6.65 | 0 | 0 |
| 3 | PV | 1.0250 | 4.66 | 85.00 | −10.86 | 0 | 0 |
| 4 | PQ | 1.0258 | −2.22 | 0 | 0 | 0 | 0 |
| 5 | PQ | 0.9956 | −3.99 | 0 | 0 | 125 | 50 |
| 6 | PQ | 1.0127 | −3.69 | 0 | 0 | 90 | 30 |
| 7 | PQ | 1.0258 | 3.72 | 0 | 0 | 0 | 0 |
| 8 | PQ | 1.0159 | 0.73 | 0 | 0 | 100 | 35 |
| 9 | PQ | 1.0324 | 1.97 | 0 | 0 | 0 | 0 |

Full branch flows are in `examples/output/ieee9-report.md`; the validation table is in `docs/VALIDATION.md`.

## Project layout

```
src/power_grid_loadflow/   models, ybus, injections, newton, gauss_seidel,
                           fast_decoupled, flows, violations, contingency,
                           scenarios, validation, report, plots, cli, io_utils
tests/                     55 unit tests (unittest, no extra test deps)
examples/                  run_examples.py + scenario JSON + generated output
docs/                      RESEARCH.md, ARCHITECTURE.md, USAGE.md, VALIDATION.md
scripts/                   run_tests.py, run_validation.py, make_preview.py
assets/preview.png         README preview from a real IEEE 9-bus run
```

## Scope and honest limitations

- Balanced, positive-sequence, steady-state model only — no dynamics, short-circuit, harmonics, or unbalanced three-phase analysis.
- Generator Q limits are *checked and reported*, but PV→PQ bus-type switching on limit violation is not implemented; tap changers and phase shifters are fixed settings, not controls.
- Branch MVA ratings used for loading percentages are stated study assumptions (the original Anderson & Fouad data set does not publish them); they are listed in `scenarios.py`.
- Dense linear algebra throughout — right-sized for teaching-scale networks (tens to a few hundred buses), not a sparse production solver like MATPOWER/pandapower.
- The IEEE 9-bus numbering/setpoints follow Anderson & Fouad; MATPOWER's `case9` is a renumbered variant with 1.0 pu generator setpoints (explained in `docs/RESEARCH.md`).

## References

See `docs/RESEARCH.md` for the full annotated list. Core sources: Anderson & Fouad, *Power System Control and Stability*; Grainger & Stevenson, *Power System Analysis*; Stott & Alsac (1974) on fast-decoupled load flow; Zimmerman, Murillo-Sánchez & Thomas (2011) on MATPOWER; Channi (2023) for the reproduced IEEE 9-bus solution table used in validation.

## License

MIT — see `LICENSE`.
