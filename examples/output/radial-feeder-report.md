# Load-flow report - Radial feeder

Radial feeder | newton-raphson | converged in 3 iterations | mismatch 5.02e-11 pu | load 67.0 MW | slack 68.24 MW | losses 1.24 MW (1.85% of load) | V 0.9849-1.0300 pu | max loading 80.7% on branch 1-2

## Buses

| Bus | Type | V (pu) | Angle (deg) | Pg (MW) | Qg (MVAr) | Pd (MW) | Qd (MVAr) |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | slack | 1.0300 | 0.00 | 68.24 | 24.86 | 0.0 | 0.0 |
| 2 | pq | 1.0148 | -0.96 | 0.00 | 0.00 | 18.0 | 7.0 |
| 3 | pq | 1.0000 | -1.91 | -0.00 | 0.00 | 22.0 | 9.0 |
| 4 | pq | 0.9902 | -2.56 | -0.00 | 0.00 | 15.0 | 6.0 |
| 5 | pq | 0.9849 | -2.89 | 0.00 | -0.00 | 12.0 | 5.0 |

## Branches

| Branch | P from (MW) | Q from (MVAr) | P to (MW) | Loss (MW) | Loading (%) |
|---|---:|---:|---:|---:|---:|
| 1-2 | 68.24 | 24.86 | -67.64 | 0.600 | 80.7 |
| 2-3 | 49.64 | 17.41 | -49.21 | 0.433 | 75.1 |
| 3-4 | 27.21 | 8.54 | -27.04 | 0.165 | 57.3 |
| 4-5 | 12.04 | 3.53 | -12.00 | 0.040 | 37.1 |

## Limit violations

- None.

Total losses: 1.238 MW (1.85% of the 67.0 MW load).
