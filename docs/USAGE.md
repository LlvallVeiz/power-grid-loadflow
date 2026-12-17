# Usage

## Install

```bash
pip install -r requirements.txt   # numpy + matplotlib only
```

No build step: run with `PYTHONPATH=src`, or `pip install .`
(pyproject.toml provides the `power-grid-loadflow` console script).

## CLI

```bash
PYTHONPATH=src python3 -m power_grid_loadflow scenarios
PYTHONPATH=src python3 -m power_grid_loadflow solve --scenario ieee9
PYTHONPATH=src python3 -m power_grid_loadflow solve --scenario ieee9 --method fd
PYTHONPATH=src python3 -m power_grid_loadflow solve --scenario ieee9 --load-scale 1.25 --output report.md --preview preview.png
PYTHONPATH=src python3 -m power_grid_loadflow contingency --scenario ieee9
PYTHONPATH=src python3 -m power_grid_loadflow validate
PYTHONPATH=src python3 -m power_grid_loadflow export --scenario three-bus --output three-bus.json
PYTHONPATH=src python3 -m power_grid_loadflow solve --input three-bus.json
```

Methods: `newton-raphson` (`nr`), `gauss-seidel` (`gs`),
`fast-decoupled` (`fd`). Report format follows the `--output` suffix
(`.md`, `.json`, `.csv` bus table).

## Custom network (JSON)

Export a built-in scenario and edit it; the schema mirrors the
dataclasses. Minimal example:

```json
{
  "name": "Two-bus demo",
  "base_mva": 100.0,
  "buses": [
    {"bus_id": 1, "bus_type": "slack", "v_set_pu": 1.02},
    {"bus_id": 2, "bus_type": "pq", "p_load_mw": 80.0, "q_load_mvar": 30.0}
  ],
  "branches": [
    {"from_bus": 1, "to_bus": 2, "r_pu": 0.02, "x_pu": 0.08, "b_pu": 0.04, "rate_mva": 120.0}
  ]
}
```

Bus fields: `bus_type` (`slack`/`pv`/`pq`), `p_load_mw`,
`q_load_mvar`, `p_gen_mw`, `q_gen_mvar`, `v_set_pu`, `angle_set_deg`,
`v_min_pu`, `v_max_pu`, `q_min_mvar`, `q_max_mvar`, `base_kv`,
`shunt_g_pu`, `shunt_b_pu`, `name`. Branch fields: `r_pu`, `x_pu`,
`b_pu` (total charging), `tap_ratio`, `shift_deg`, `rate_mva`,
`in_service`, `name`. Impedances are per-unit on `base_mva`.

## Library

```python
from power_grid_loadflow import Bus, Branch, BusType, Network, solve
from power_grid_loadflow import branch_flows, check_violations, run_n_minus_1

net = Network("demo", 100.0,
              [Bus(1, BusType.SLACK, v_set_pu=1.02),
               Bus(2, BusType.PQ, p_load_mw=80.0, q_load_mvar=30.0)],
              [Branch(1, 2, 0.02, 0.08, 0.04, rate_mva=120.0)])
result = solve(net, "nr")
print(result.bus_table())
print([f.as_dict() for f in branch_flows(result)])
print(check_violations(result))
```

## Regenerating outputs and tests

```bash
python3 examples/run_examples.py   # examples/output/* + assets/preview.png
python3 scripts/run_tests.py       # 55 unit tests
python3 scripts/run_validation.py  # IEEE 9-bus vs published table, 3 solvers
python3 scripts/make_preview.py    # assets/preview.png only
```
