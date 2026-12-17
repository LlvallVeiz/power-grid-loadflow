import unittest

import numpy as np

from power_grid_loadflow.fast_decoupled import solve_fast_decoupled
from power_grid_loadflow.gauss_seidel import solve_gauss_seidel
from power_grid_loadflow.newton import solve_newton_raphson
from power_grid_loadflow.scenarios import ieee9, radial_feeder, three_bus
from power_grid_loadflow.solvers import solve


class TestGaussSeidel(unittest.TestCase):
    def test_agrees_with_newton_on_ieee9(self):
        nr = solve_newton_raphson(ieee9())
        gs = solve_gauss_seidel(ieee9())
        self.assertTrue(gs.converged)
        np.testing.assert_allclose(gs.voltage, nr.voltage, atol=1e-7)

    def test_needs_many_more_iterations_than_newton(self):
        self.assertGreater(solve_gauss_seidel(ieee9()).iterations,
                           10 * solve_newton_raphson(ieee9()).iterations)

    def test_acceleration_helps_and_validates(self):
        plain = solve_gauss_seidel(ieee9())
        fast = solve_gauss_seidel(ieee9(), acceleration=1.4)
        self.assertTrue(fast.converged)
        self.assertLess(fast.iterations, plain.iterations)
        with self.assertRaises(ValueError):
            solve_gauss_seidel(ieee9(), acceleration=2.0)


class TestFastDecoupled(unittest.TestCase):
    def test_agrees_with_newton_on_all_scenarios(self):
        for factory in (ieee9, three_bus, radial_feeder):
            nr = solve_newton_raphson(factory())
            fd = solve_fast_decoupled(factory())
            self.assertTrue(fd.converged, factory().name)
            np.testing.assert_allclose(fd.voltage, nr.voltage, atol=1e-7)

    def test_iteration_count_between_nr_and_gs(self):
        fd = solve_fast_decoupled(ieee9()).iterations
        self.assertGreater(fd, solve_newton_raphson(ieee9()).iterations)
        self.assertLess(fd, solve_gauss_seidel(ieee9()).iterations)


class TestDispatch(unittest.TestCase):
    def test_aliases_and_unknown_method(self):
        self.assertTrue(solve(ieee9(), "nr").converged)
        self.assertTrue(solve(three_bus(), "fd").converged)
        with self.assertRaises(ValueError):
            solve(ieee9(), "dc-approx")


if __name__ == "__main__":
    unittest.main()
