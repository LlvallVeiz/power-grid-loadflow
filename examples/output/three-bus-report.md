# Load-flow report - Three-bus teaching case

Three-bus teaching case | newton-raphson | converged in 3 iterations | mismatch 5.79e-12 pu | load 110.0 MW | slack 51.56 MW | losses 1.56 MW (1.41% of load) | V 0.9901-1.0200 pu | max loading 57.0% on branch 1-3

## Buses

| Bus | Type | V (pu) | Angle (deg) | Pg (MW) | Qg (MVAr) | Pd (MW) | Qd (MVAr) |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | slack | 1.0200 | 0.00 | 51.56 | 4.46 | 0.0 | 0.0 |
| 2 | pv | 1.0100 | 0.23 | 60.00 | 34.97 | 0.0 | 0.0 |
| 3 | pq | 0.9901 | -1.75 | 0.00 | 0.00 | 110.0 | 40.0 |

## Branches

| Branch | P from (MW) | Q from (MVAr) | P to (MW) | Loss (MW) | Loading (%) |
|---|---:|---:|---:|---:|---:|
| 1-3 | 61.77 | 29.43 | -60.85 | 0.918 | 57.0 |
| 2-3 | 49.79 | 9.70 | -49.15 | 0.637 | 50.7 |
| 1-2 (tap 1.02) | -10.21 | -24.98 | 10.21 | 0.000 | 30.3 |

## Limit violations

- None.

Total losses: 1.555 MW (1.41% of the 110.0 MW load).
