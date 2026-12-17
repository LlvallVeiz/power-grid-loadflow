# Changelog

## 1.0.0 - 2026-12-17

- Initial release: slack/PV/PQ network model with pi-model branches
  (tap ratio + phase shift), Ybus construction, and three from-scratch
  solvers (Newton-Raphson polar with analytic Jacobian, Gauss-Seidel
  with acceleration, fast-decoupled BX).
- Branch flows/losses/loading, voltage/overload/Q-limit checks, and
  N-1 contingency screening with islanding detection.
- Scenarios: IEEE 9-bus (WSCC, Anderson & Fouad), 1.25x-load variant,
  three-bus teaching case, radial feeder.
- IEEE 9-bus validated against the published solution table
  (max voltage error 0.00037 pu); 55 unit tests.
- CLI (solve/contingency/validate/scenarios/export), JSON network
  import/export, Markdown/CSV/JSON reports, Matplotlib figures and a
  README preview generated from a real run.
