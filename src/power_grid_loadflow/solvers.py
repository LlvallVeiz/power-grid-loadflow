"""Solver dispatch by name."""
from __future__ import annotations

from .fast_decoupled import solve_fast_decoupled
from .gauss_seidel import solve_gauss_seidel
from .models import Network
from .newton import solve_newton_raphson
from .results import LoadFlowResult

SOLVERS = {
    "newton-raphson": solve_newton_raphson,
    "gauss-seidel": solve_gauss_seidel,
    "fast-decoupled": solve_fast_decoupled,
}
ALIASES = {"nr": "newton-raphson", "gs": "gauss-seidel", "fd": "fast-decoupled",
           "fdxb": "fast-decoupled"}


def solve(network: Network, method: str = "newton-raphson", **kwargs) -> LoadFlowResult:
    key = ALIASES.get(method.lower(), method.lower())
    if key not in SOLVERS:
        raise ValueError(f"unknown method {method!r}; choose from {sorted(SOLVERS)}")
    return SOLVERS[key](network, **kwargs)
