# Research notes

## The problem

Load flow (power flow) is the steady-state backbone calculation of power
systems engineering: given generator dispatch and loads on a network of
lines and transformers, solve for every bus voltage magnitude and angle,
then derive branch flows and losses. The equations are nonlinear
(P and Q injections are products of voltages), so they are solved
iteratively. Planning, operations, contingency analysis and market
clearing all sit on top of this calculation.

## Bus types and the equation count

Each bus has four quantities (P, Q, |V|, angle); two are specified and
two are solved:

- **Slack (reference) bus** — |V| and angle fixed; P and Q solved. It
  absorbs the mismatch between scheduled generation, load and losses,
  which cannot be known before solving.
- **PV (generator) bus** — P and |V| fixed; Q and angle solved.
- **PQ (load) bus** — P and Q fixed; |V| and angle solved.

For n buses with n_PV generator buses, the Newton system has
(n − 1) angle unknowns + (n − 1 − n_PV) voltage unknowns. The IEEE
9-bus case: 8 + 6 = 14 equations.

## Methods implemented

1. **Newton-Raphson, polar form** (Grainger & Stevenson, ch. 9).
   Mismatches ΔP (non-slack) and ΔQ (PQ) are driven to zero with the
   analytic Jacobian blocks H = ∂P/∂θ, N = V∂P/∂V, M = ∂Q/∂θ,
   L = V∂Q/∂V. Quadratic convergence near the solution: 4 iterations
   to 1e-10 pu on IEEE 9-bus from a flat start. The Jacobian here is
   verified against central finite differences in the test suite.
2. **Gauss-Seidel** — the original nodal-iteration method; PV buses
   recompute Q each sweep and are rescaled to their voltage setpoint.
   Linear convergence: 252 sweeps on the same case/tolerance. Kept as
   the teaching baseline that shows *why* Newton won.
3. **Fast-decoupled (BX)** — Stott & Alsac (1974). Exploits weak
   P–θ / Q–V coupling in transmission networks (high X/R): the
   Jacobian is replaced by two constant susceptance matrices B′
   (series 1/x only) and B″ = −Im(Ybus) on PQ buses, factorised once.
   8 iterations here; each iteration is two triangular solves instead
   of a fresh Jacobian factorisation, which is the point at scale.

## Branch model

Pi model: series r + jx, total line-charging susceptance b split
between the ends. Off-nominal tap ratio and phase shift on the from
side follow the MATPOWER convention
(Yff = (ys + jb/2)/|a|², Yft = −ys/conj(a), Ytf = −ys/a, Ytt = ys + jb/2),
so results are directly comparable with MATPOWER/pandapower output.

## The IEEE 9-bus case and its two numberings

The 9-bus, 3-generator system originates from the Western Systems
Coordinating Council (WSCC) and is tabulated in Anderson & Fouad,
*Power System Control and Stability*, with generator setpoints
1.04/1.025/1.025 pu and loads of 125/50, 90/30, 100/35 MW/MVAr at
buses 5, 6, 8 (100 MVA base). That is the variant implemented here,
because its solved state is widely reproduced in the literature and
can therefore be used as a validation target.

MATPOWER's `case9` (based on Chow's book, p. 70) is the *same physical
network renumbered* — loads at buses 5, 7, 9, generator transformers
to buses 4, 8, 6 — and with all generator voltage setpoints at
1.0 pu, so its solved voltages differ. Mixing the two numberings is
a classic source of "my load flow is wrong" confusion; this project
documents which one it uses everywhere the data appears.

Branch MVA ratings are not part of the original data set. The ratings
in `scenarios.py` are explicit study assumptions (chosen above
base-case flows) used only for loading percentages and overload flags.

## N-1 screening

Reliability practice requires the system to survive any single element
outage ("N-1 secure"). The screener here re-solves the full AC load
flow for each branch outage — brute force, no linearised distribution
factors — and ranks outcomes by islanding, violations, loading and
voltage depth. On IEEE 9-bus the three generator step-up transformers
are radial: their outage islands a generator (a modelling fact of
this small system, reported as such rather than hidden). The worst
survivable outage, 4-5, leaves bus 5 at 0.8388 pu because the 125 MW
load there is then fed only through the long 5-7 path.

## What production tools do differently

MATPOWER and pandapower use sparse factorisations, enforce generator
Q limits by PV→PQ switching, model controls (tap changers, shunts,
FACTS), and scale to tens of thousands of buses. This project
deliberately stays dense and explicit so every matrix can be printed
and checked by hand; the trade-off is stated in the README.

## References

1. P. M. Anderson and A. A. Fouad, *Power System Control and
   Stability*, 2nd ed., Wiley-IEEE Press, 2003. Source of the WSCC
   9-bus data and setpoints used here.
2. J. J. Grainger and W. D. Stevenson Jr., *Power System Analysis*,
   McGraw-Hill, 1994. Newton-Raphson polar formulation and Jacobian
   blocks (ch. 9); Gauss-Seidel formulation.
3. B. Stott and O. Alsac, "Fast Decoupled Load Flow," *IEEE
   Transactions on Power Apparatus and Systems*, vol. 93, no. 3,
   pp. 859–869, 1974. https://doi.org/10.1109/TPAS.1974.293985
4. R. D. Zimmerman, C. E. Murillo-Sánchez and R. J. Thomas,
   "MATPOWER: Steady-State Operations, Planning, and Analysis Tools
   for Power Systems Research and Education," *IEEE Transactions on
   Power Systems*, vol. 26, no. 1, pp. 12–19, 2011.
   https://doi.org/10.1109/TPWRS.2010.2051168
5. MATPOWER `case9.m` data file (renumbered variant, Chow p. 70):
   https://people.ece.ubc.ca/~hameda/download_files/case9.m
6. MATPOWER User's Manual, "Running a Simulation" (Newton power flow
   on the 9-bus system): https://matpower.app/manual/matpower/RunningaSimulation.html
7. H. K. Channi, "An Approach for Load Flow and Load Dispatch
   Analysis of IEEE-9 Bus System," 2023. Table 3 reproduces the
   Anderson & Fouad solved state used as the validation target:
   https://www.researchgate.net/publication/378272319_An_Approach_for_Load_Flow_and_Load_Dispatch_Analysis_of_IEEE-9_Bus_System
8. H. Saadat, *Power System Analysis*, 3rd ed., PSA Publishing,
   2010. Load-flow methods and worked examples.
