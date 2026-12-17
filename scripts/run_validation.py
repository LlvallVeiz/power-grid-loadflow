"""Validate IEEE 9-bus against the published table for all three solvers."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from power_grid_loadflow.validation import TOLERANCES, validate_ieee9  # noqa: E402

if __name__ == "__main__":
    ok = True
    for method in ("newton-raphson", "fast-decoupled", "gauss-seidel"):
        report = validate_ieee9(method)
        ok &= report.passed
        print(f"{method}: {'PASSED' if report.passed else 'FAILED'} "
              f"({report.result.iterations} iterations); max errors "
              + ", ".join(f"{k}={v:.4g} (tol {TOLERANCES[k]:g})"
                          for k, v in report.max_errors.items()))
    sys.exit(0 if ok else 1)
