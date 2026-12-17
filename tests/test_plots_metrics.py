import tempfile
import unittest
from pathlib import Path

from power_grid_loadflow.metrics import format_headline, headline_metrics
from power_grid_loadflow.newton import solve_newton_raphson
from power_grid_loadflow.plots import (bus_positions, save_branch_loading,
                                       save_convergence, save_preview,
                                       save_voltage_profile)
from power_grid_loadflow.scenarios import ieee9, three_bus
from power_grid_loadflow.solvers import solve


class TestMetrics(unittest.TestCase):
    def test_headline_numbers(self):
        result = solve_newton_raphson(ieee9())
        metrics = headline_metrics(result)
        self.assertAlmostEqual(metrics["total_load_mw"], 315.0)
        self.assertAlmostEqual(metrics["slack_p_mw"], 71.64, places=2)
        self.assertAlmostEqual(metrics["losses_mw"], 4.64, places=2)
        self.assertEqual(metrics["most_loaded_branch"], "2-7")
        self.assertEqual(metrics["violation_count"], 0)
        self.assertIn("71.64 MW", format_headline(metrics))


class TestPlots(unittest.TestCase):
    def test_figures_written_and_nonempty(self):
        result = solve_newton_raphson(ieee9())
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for path in (save_preview(result, tmp / "preview.png"),
                         save_voltage_profile(result, tmp / "v.png"),
                         save_branch_loading(result, tmp / "loading.png"),
                         save_convergence([solve(ieee9(), m) for m in ("nr", "fd")],
                                          tmp / "conv.png")):
                self.assertTrue(path.exists())
                self.assertGreater(path.stat().st_size, 5000)

    def test_generic_layout_for_other_networks(self):
        positions = bus_positions(three_bus())
        self.assertEqual(sorted(positions), [1, 2, 3])


if __name__ == "__main__":
    unittest.main()
