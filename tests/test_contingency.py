import unittest

from power_grid_loadflow.contingency import run_n_minus_1
from power_grid_loadflow.scenarios import ieee9, radial_feeder


class TestContingency(unittest.TestCase):
    def test_ieee9_outcomes(self):
        outcomes = run_n_minus_1(ieee9())
        self.assertEqual(len(outcomes), 9)
        islanded = {o.outaged_branch for o in outcomes if o.status == "islanded"}
        # The three generator step-up transformers are radial connections.
        self.assertEqual(islanded, {"1-4", "2-7", "3-9"})
        solved = [o for o in outcomes if o.status == "solved"]
        self.assertEqual(len(solved), 6)
        self.assertTrue(all(o.converged for o in solved))

    def test_worst_solved_outage_is_4_5(self):
        outcomes = run_n_minus_1(ieee9())
        solved = [o for o in outcomes if o.status == "solved"]
        worst = min(solved, key=lambda o: o.min_voltage_pu)
        self.assertEqual(worst.outaged_branch, "4-5")
        self.assertLess(worst.min_voltage_pu, 0.95)
        self.assertGreaterEqual(worst.violation_count, 1)

    def test_ranking_puts_islanded_first(self):
        outcomes = run_n_minus_1(ieee9())
        severities = [o.severity for o in outcomes]
        self.assertEqual(severities, sorted(severities, reverse=True))

    def test_radial_feeder_every_outage_islands(self):
        outcomes = run_n_minus_1(radial_feeder())
        self.assertTrue(all(o.status == "islanded" for o in outcomes))

    def test_base_network_untouched(self):
        net = ieee9()
        run_n_minus_1(net)
        self.assertTrue(all(b.in_service for b in net.branches))


if __name__ == "__main__":
    unittest.main()
