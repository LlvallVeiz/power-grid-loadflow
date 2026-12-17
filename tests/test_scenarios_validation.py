import unittest

from power_grid_loadflow.scenarios import SCENARIOS, get_scenario, ieee9
from power_grid_loadflow.solvers import solve
from power_grid_loadflow.validation import IEEE9_REFERENCE, TOLERANCES, validate_ieee9


class TestScenarios(unittest.TestCase):
    def test_all_scenarios_solve_with_newton(self):
        for name in SCENARIOS:
            result = solve(get_scenario(name), "nr")
            self.assertTrue(result.converged, name)

    def test_ieee9_totals(self):
        net = ieee9()
        self.assertEqual(len(net.buses), 9)
        self.assertEqual(len(net.branches), 9)
        self.assertAlmostEqual(net.total_load_mw, 315.0)
        self.assertAlmostEqual(net.total_load_mvar, 115.0)

    def test_unknown_scenario(self):
        with self.assertRaises(KeyError):
            get_scenario("ieee118")


class TestValidation(unittest.TestCase):
    def test_published_table_agreement(self):
        report = validate_ieee9()
        self.assertTrue(report.passed, report.max_errors)
        for key, tol in TOLERANCES.items():
            self.assertLessEqual(report.max_errors[key], tol)

    def test_reference_covers_all_buses(self):
        self.assertEqual(sorted(IEEE9_REFERENCE), list(range(1, 10)))

    def test_other_solvers_also_validate(self):
        self.assertTrue(validate_ieee9("fast-decoupled").passed)
        self.assertTrue(validate_ieee9("gauss-seidel").passed)


if __name__ == "__main__":
    unittest.main()
