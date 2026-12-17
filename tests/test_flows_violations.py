import unittest

from power_grid_loadflow.flows import branch_flows, most_loaded_branch, total_branch_losses_mw
from power_grid_loadflow.newton import solve_newton_raphson
from power_grid_loadflow.scenarios import ieee9, ieee9_stressed, radial_feeder
from power_grid_loadflow.violations import check_violations


class TestFlows(unittest.TestCase):
    def setUp(self):
        self.result = solve_newton_raphson(ieee9())
        self.flows = {f.name: f for f in branch_flows(self.result)}

    def test_branch_losses_sum_to_total(self):
        self.assertAlmostEqual(total_branch_losses_mw(self.result),
                               self.result.total_losses_mw, places=9)

    def test_transformer_branches_have_no_active_loss(self):
        for name in ("1-4", "2-7", "3-9"):
            self.assertAlmostEqual(self.flows[name].loss_mw, 0.0, places=9)

    def test_generator_branch_carries_dispatch(self):
        self.assertAlmostEqual(self.flows["2-7"].p_from_mw, 163.0, places=6)
        self.assertAlmostEqual(self.flows["3-9"].p_from_mw, 85.0, places=6)

    def test_loading_percentage(self):
        worst = most_loaded_branch(self.result)
        self.assertEqual(worst.name, "2-7")
        self.assertAlmostEqual(worst.loading_pct, 100 * max(worst.s_from_mva, worst.s_to_mva) / 250.0, places=9)
        self.assertLess(worst.loading_pct, 100.0)

    def test_out_of_service_flow_is_zero(self):
        result = solve_newton_raphson(ieee9().without_branch("8-9"))
        flow = next(f for f in branch_flows(result) if f.name == "8-9")
        self.assertFalse(flow.in_service)
        self.assertEqual(flow.p_from_mw, 0.0)


class TestViolations(unittest.TestCase):
    def test_base_case_clean(self):
        self.assertEqual(check_violations(solve_newton_raphson(ieee9())), [])

    def test_tight_voltage_band_flags_load_buses(self):
        result = solve_newton_raphson(ieee9())
        violations = check_violations(result, v_min_pu=1.01, v_max_pu=1.03)
        kinds = {v.kind for v in violations}
        self.assertIn("voltage-low", kinds)
        self.assertIn("voltage-high", kinds)  # slack at 1.04 pu

    def test_stressed_case_still_solves(self):
        result = solve_newton_raphson(ieee9_stressed(1.25))
        self.assertTrue(result.converged)
        self.assertLess(result.min_voltage_pu,
                        solve_newton_raphson(ieee9()).min_voltage_pu)

    def test_overload_detection(self):
        net = radial_feeder()
        net.branches[0].rate_mva = 10.0  # far below the ~67 MW through-flow
        violations = check_violations(solve_newton_raphson(net))
        self.assertTrue(any(v.kind == "branch-overload" for v in violations))


if __name__ == "__main__":
    unittest.main()
