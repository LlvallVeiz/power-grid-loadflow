"""Regenerate assets/preview.png from a fresh IEEE 9-bus Newton solve."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from power_grid_loadflow.plots import save_preview      # noqa: E402
from power_grid_loadflow.scenarios import ieee9          # noqa: E402
from power_grid_loadflow.solvers import solve            # noqa: E402

if __name__ == "__main__":
    result = solve(ieee9(), "newton-raphson")
    path = save_preview(result, ROOT / "assets" / "preview.png")
    print(f"wrote {path} (losses {result.total_losses_mw:.2f} MW, "
          f"V {result.min_voltage_pu:.4f}-{result.max_voltage_pu:.4f} pu)")
