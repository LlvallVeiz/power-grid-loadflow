import unittest

import numpy as np

from power_grid_loadflow.injections import equation_masks, flat_start, mismatch_pu
from power_grid_loadflow.models import Bus, BusType, Network
from power_grid_loadflow.newton import polar_jacobian, solve_newton_raphson
from power_grid_loadflow.scenarios import ieee9, radial_feeder, three_bus
from power_grid_loadflow.ybus import build_ybus


class TestNewtonRaphson(unittest.TestCase):
    def test_ieee9_converges_fast(self):
        result = solve_newton_raphson(ieee9())
        self.assertTrue(result.converged)
        self.assertLessEqual(result.iterations, 6)
        self.assertLess(result.final_mismatch_pu, 1e-10)

    def test_slack_and_pv_setpoints_held(self):
        result = solve_newton_raphson(ieee9())
        self.assertAlmostEqual(result.v_mag_pu[0], 1.04, places=12)
        self.assertAlmostEqual(result.v_angle_deg[0], 0.0, places=12)
        self.assertAlmostEqual(result.v_mag_pu[1], 1.025, places=12)
        self.assertAlmostEqual(result.p_gen_mw[1], 163.0, places=6)
        self.assertAlmostEqual(result.p_gen_mw[2], 85.0, places=6)

    def test_power_balance(self):
        result = solve_newton_raphson(ieee9())
        self.assertAlmostEqual(result.total_generation_mw,
                               result.total_load_mw + result.total_losses_mw, places=9)
        self.assertGreater(result.total_losses_mw, 0.0)

    def test_quadratic_convergence_signature(self):
        history = solve_newton_raphson(ieee9()).mismatch_history_pu
        # Mismatch collapses by orders of magnitude near the solution.
        self.assertLess(history[-1], history[-2] ** 1.5)

    def test_jacobian_matches_finite_differences(self):
        net = three_bus()
        ybus = build_ybus(net)
        voltage = flat_start(net) * np.exp(1j * np.radians([0.0, 3.0, -2.0]))
        voltage = np.abs(voltage) * np.array([1.0, 1.0, 0.98]) * np.exp(1j * np.angle(voltage))
        analytic = polar_jacobian(net, ybus, voltage)
        p_mask, q_mask = equation_masks(net)
        # Numerical Jacobian of calculated injections wrt [theta, ln V].
        def injections(theta, ln_v):
            v = np.exp(ln_v) * np.exp(1j * theta)
            dp, dq = mismatch_pu(net, ybus, v)
            # mismatch = specified - calculated, so d(calc) = -d(mismatch)
            return -np.concatenate([dp[p_mask], dq[q_mask]])
        theta0, ln_v0 = np.angle(voltage), np.log(np.abs(voltage))
        cols = []
        eps = 1e-7
        for i in np.where(p_mask)[0]:
            step = np.zeros(len(theta0)); step[i] = eps
            cols.append((injections(theta0 + step, ln_v0)
                         - injections(theta0 - step, ln_v0)) / (2 * eps))
        for i in np.where(q_mask)[0]:
            step = np.zeros(len(ln_v0)); step[i] = eps
            cols.append((injections(theta0, ln_v0 + step)
                         - injections(theta0, ln_v0 - step)) / (2 * eps))
        np.testing.assert_allclose(analytic, np.column_stack(cols), atol=1e-5)

    def test_radial_voltage_sags_monotonically(self):
        result = solve_newton_raphson(radial_feeder())
        self.assertTrue(result.converged)
        self.assertTrue(np.all(np.diff(result.v_mag_pu) < 0))

    def test_islanded_network_rejected(self):
        with self.assertRaises(ValueError):
            solve_newton_raphson(ieee9().without_branch("2-7"))

    def test_two_bus_lossless_angle(self):
        # Lossless line x=0.1, slack 1.0 pu, PQ load 50 MW / 0 MVAr:
        # P = V1 V2 sin(delta)/x with Q2=0 -> V2 = cos(delta), so
        # sin(2 delta) = 2 P x = 0.1 -> delta = asin(0.1)/2.
        from power_grid_loadflow.models import Branch
        net = Network("two-bus", 100.0,
                      [Bus(1, BusType.SLACK), Bus(2, BusType.PQ, p_load_mw=50.0)],
                      [Branch(1, 2, 0.0, 0.1)])
        result = solve_newton_raphson(net)
        delta = np.degrees(np.arcsin(0.1) / 2)
        self.assertTrue(result.converged)
        self.assertAlmostEqual(result.v_angle_deg[1], -delta, places=8)
        self.assertAlmostEqual(result.v_mag_pu[1], np.cos(np.radians(delta)), places=8)
        self.assertAlmostEqual(result.total_losses_mw, 0.0, places=9)


if __name__ == "__main__":
    unittest.main()
