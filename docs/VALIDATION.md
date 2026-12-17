# Validation

## Target

The IEEE 9-bus (WSCC, Anderson & Fouad numbering/setpoints) solved
state as reproduced in Channi (2023), Table 3 — Newton-Raphson results
rounded to 3 decimals for voltage, 1 decimal for angle/MW/MVAr:

| Bus | V ref (pu) | Angle ref (°) | Pg ref (MW) | Qg ref (MVAr) |
|---:|---:|---:|---:|---:|
| 1 | 1.040 | 0.0 | 71.6 | 27.0 |
| 2 | 1.025 | 9.3 | 163.0 | 6.7 |
| 3 | 1.025 | 4.7 | 85.0 | −10.9 |
| 4 | 1.026 | −2.2 | 0.0 | 0.0 |
| 5 | 0.996 | −4.0 | 0.0 | 0.0 |
| 6 | 1.013 | −3.7 | 0.0 | 0.0 |
| 7 | 1.026 | 3.7 | 0.0 | 0.0 |
| 8 | 1.016 | 0.7 | 0.0 | 0.0 |
| 9 | 1.032 | 2.0 | 0.0 | 0.0 |

## Tolerances (honest, rounding-aware)

The reference table is rounded, so demanding agreement beyond its
printed precision would be meaningless. Tolerances are set just above
the rounding granularity: voltage 0.0015 pu, angle 0.1°, generation
0.6 MW/MVAr. Passing means "matches the published table to its printed
precision", nothing more.

## Measured agreement (actual run, all three solvers)

```
newton-raphson: PASSED (4 iterations);   max errors v_pu=0.0003691, angle_deg=0.03525, p_gen_mw=0.04102, q_gen_mvar=0.04634
fast-decoupled: PASSED (8 iterations);   max errors v_pu=0.0003691, angle_deg=0.03525, p_gen_mw=0.04102, q_gen_mvar=0.04634
gauss-seidel:   PASSED (252 iterations); max errors v_pu=0.0003691, angle_deg=0.03525, p_gen_mw=0.04102, q_gen_mvar=0.04634
```

Reproduce with `python3 scripts/run_validation.py` or
`PYTHONPATH=src python3 -m power_grid_loadflow validate`.
Machine-readable detail: `examples/output/ieee9-validation.json`.

## Independent internal checks (test suite)

- Analytic Jacobian vs central finite differences (atol 1e-5).
- Two-bus lossless line vs the closed-form solution
  sin(2δ) = 2Px, V2 = cos δ (agreement to 1e-8).
- Branch I²r losses sum to generation − load (1e-9 MW).
- Ybus row sums equal incident line-charging susceptances; symmetry
  without tap/shift; tap block vs hand-derived values.
- All three solvers agree on solved voltages (atol 1e-7) on every
  scenario; PV/slack setpoints held exactly; radial-feeder voltage
  sags monotonically.
- N-1: the three radial generator transformers island; worst
  survivable outage is 4-5 with bus 5 below 0.95 pu.

## Known non-goals

No comparison against a live MATPOWER/pandapower run is claimed —
neither tool is a dependency here. The published-table check above is
the external validation; everything else is internal consistency.
