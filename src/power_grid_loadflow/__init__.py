"""power-grid-loadflow: AC load-flow analysis from first principles.

Newton-Raphson (polar), Gauss-Seidel and fast-decoupled solvers over a
pi-model network with slack/PV/PQ buses, branch flows, losses, limit
checks and N-1 contingency screening. Validated on the IEEE 9-bus
(WSCC) system against the published solution table.
"""
from .contingency import ContingencyOutcome, run_n_minus_1
from .flows import BranchFlow, branch_flows, most_loaded_branch, total_branch_losses_mw
from .metrics import format_headline, headline_metrics
from .models import Branch, Bus, BusType, Network
from .results import LoadFlowResult
from .scenarios import SCENARIOS, get_scenario, ieee9, ieee9_stressed, radial_feeder, three_bus
from .solvers import SOLVERS, solve
from .validation import validate_ieee9
from .violations import Violation, check_violations
from .ybus import build_ybus

__version__ = "1.0.0"
__all__ = [
    "Branch", "BranchFlow", "Bus", "BusType", "ContingencyOutcome",
    "LoadFlowResult", "Network", "SCENARIOS", "SOLVERS", "Violation",
    "branch_flows", "build_ybus", "check_violations", "format_headline",
    "get_scenario", "headline_metrics", "ieee9", "ieee9_stressed",
    "most_loaded_branch", "radial_feeder", "run_n_minus_1", "solve",
    "three_bus", "total_branch_losses_mw", "validate_ieee9",
]
