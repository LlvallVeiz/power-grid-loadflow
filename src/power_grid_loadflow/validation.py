"""Validation of the IEEE 9-bus solution against the published table.

Reference values are the Newton-Raphson load-flow results for the WSCC
9-bus system as reproduced in Channi (2023), Table 3, which tabulates
the Anderson & Fouad case rounded to 3 decimals (voltage), 1 decimal
(angle, MW, MVAr). Tolerances below are set just above that rounding
granularity, so agreement means "matches the published table to its
printed precision" - not a claim of extra significant figures.
"""
from __future__ import annotations

from dataclasses import dataclass

from .results import LoadFlowResult
from .scenarios import ieee9
from .solvers import solve

# bus: (V pu, angle deg, Pg MW, Qg MVAr) - Channi (2023), Table 3.
IEEE9_REFERENCE = {
    1: (1.040, 0.0, 71.6, 27.0),
    2: (1.025, 9.3, 163.0, 6.7),
    3: (1.025, 4.7, 85.0, -10.9),
    4: (1.026, -2.2, 0.0, 0.0),
    5: (0.996, -4.0, 0.0, 0.0),
    6: (1.013, -3.7, 0.0, 0.0),
    7: (1.026, 3.7, 0.0, 0.0),
    8: (1.016, 0.7, 0.0, 0.0),
    9: (1.032, 2.0, 0.0, 0.0),
}
TOLERANCES = {"v_pu": 0.0015, "angle_deg": 0.1, "p_gen_mw": 0.6, "q_gen_mvar": 0.6}


@dataclass
class ValidationReport:
    result: LoadFlowResult
    rows: list[dict]
    max_errors: dict
    passed: bool

    def as_dict(self) -> dict:
        return {"passed": self.passed, "tolerances": TOLERANCES,
                "max_errors": self.max_errors, "rows": self.rows,
                "solver": self.result.summary()}


def validate_ieee9(method: str = "newton-raphson") -> ValidationReport:
    result = solve(ieee9(), method)
    rows, max_errors = [], {k: 0.0 for k in TOLERANCES}
    for bus_id, (v_ref, ang_ref, p_ref, q_ref) in IEEE9_REFERENCE.items():
        row = result.bus_row(bus_id)
        errors = {
            "v_pu": abs(row["v_pu"] - v_ref),
            "angle_deg": abs(row["angle_deg"] - ang_ref),
            "p_gen_mw": abs(row["p_gen_mw"] - p_ref),
            "q_gen_mvar": abs(row["q_gen_mvar"] - q_ref),
        }
        for key, err in errors.items():
            max_errors[key] = max(max_errors[key], err)
        rows.append({"bus": bus_id, "v_pu": row["v_pu"], "v_ref_pu": v_ref,
                     "angle_deg": row["angle_deg"], "angle_ref_deg": ang_ref,
                     "p_gen_mw": row["p_gen_mw"], "p_ref_mw": p_ref,
                     "q_gen_mvar": row["q_gen_mvar"], "q_ref_mvar": q_ref,
                     **{f"err_{k}": v for k, v in errors.items()}})
    passed = result.converged and all(
        max_errors[k] <= TOLERANCES[k] for k in TOLERANCES)
    return ValidationReport(result, rows, max_errors, passed)
