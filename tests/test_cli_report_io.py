import json
import tempfile
import unittest
from pathlib import Path

from power_grid_loadflow.cli import main
from power_grid_loadflow.io_utils import (load_network_json, network_from_dict,
                                          network_to_dict, save_network_json)
from power_grid_loadflow.newton import solve_newton_raphson
from power_grid_loadflow.report import branch_csv, bus_csv, json_report, markdown_report
from power_grid_loadflow.scenarios import ieee9, three_bus


class TestIO(unittest.TestCase):
    def test_json_round_trip_preserves_solution(self):
        net = ieee9()
        clone = network_from_dict(network_to_dict(net))
        a, b = solve_newton_raphson(net), solve_newton_raphson(clone)
        self.assertAlmostEqual(a.total_losses_mw, b.total_losses_mw, places=12)

    def test_save_and_load_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = save_network_json(three_bus(), Path(tmp) / "case.json")
            loaded = load_network_json(path)
            self.assertEqual(loaded.name, three_bus().name)
            self.assertAlmostEqual(loaded.branches[2].tap_ratio, 1.02)


class TestReport(unittest.TestCase):
    def setUp(self):
        self.result = solve_newton_raphson(ieee9())

    def test_markdown_contains_tables_and_losses(self):
        text = markdown_report(self.result)
        self.assertIn("## Buses", text)
        self.assertIn("## Branches", text)
        self.assertIn(f"{self.result.total_losses_mw:.3f} MW", text)

    def test_csv_row_counts(self):
        self.assertEqual(len(bus_csv(self.result).strip().splitlines()), 10)   # header + 9
        self.assertEqual(len(branch_csv(self.result).strip().splitlines()), 10)

    def test_json_report_parses(self):
        payload = json.loads(json_report(self.result))
        self.assertTrue(payload["summary"]["converged"])
        self.assertEqual(len(payload["buses"]), 9)
        self.assertEqual(payload["violations"], [])


class TestCLI(unittest.TestCase):
    def test_scenarios_and_validate(self):
        self.assertEqual(main(["scenarios"]), 0)
        self.assertEqual(main(["validate"]), 0)
        self.assertEqual(main(["validate", "--method", "fd"]), 0)

    def test_solve_to_file_and_contingency(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "report.md"
            self.assertEqual(main(["solve", "--scenario", "three-bus",
                                   "--output", str(out)]), 0)
            self.assertIn("Three-bus", out.read_text(encoding="utf-8"))
            exported = Path(tmp) / "ieee9.json"
            self.assertEqual(main(["export", "--scenario", "ieee9",
                                   "--output", str(exported)]), 0)
            self.assertEqual(main(["solve", "--input", str(exported),
                                   "--output", str(Path(tmp) / "r.json")]), 0)
        self.assertEqual(main(["contingency", "--scenario", "ieee9"]), 0)


if __name__ == "__main__":
    unittest.main()
