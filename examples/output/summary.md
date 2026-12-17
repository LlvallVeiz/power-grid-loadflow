# Example run summary

- IEEE 9-bus (WSCC) | newton-raphson | converged in 4 iterations | mismatch 1.66e-14 pu | load 315.0 MW | slack 71.64 MW | losses 4.64 MW (1.47% of load) | V 0.9956-1.0400 pu | max loading 65.3% on branch 2-7
- IEEE 9-bus (WSCC) (load x1.25) | newton-raphson | converged in 4 iterations | mismatch 6.88e-14 pu | load 393.8 MW | slack 150.86 MW | losses 5.11 MW (1.30% of load) | V 0.9765-1.0400 pu | max loading 65.7% on branch 2-7
- Radial feeder | newton-raphson | converged in 3 iterations | mismatch 5.02e-11 pu | load 67.0 MW | slack 68.24 MW | losses 1.24 MW (1.85% of load) | V 0.9849-1.0300 pu | max loading 80.7% on branch 1-2
- Three-bus teaching case | newton-raphson | converged in 3 iterations | mismatch 5.79e-12 pu | load 110.0 MW | slack 51.56 MW | losses 1.56 MW (1.41% of load) | V 0.9901-1.0200 pu | max loading 57.0% on branch 1-3

IEEE 9-bus validation: PASSED (max voltage error 0.0004 pu, max angle error 0.035 deg).
