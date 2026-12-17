import unittest

import numpy as np

from power_grid_loadflow.models import Branch, Bus, BusType, Network
from power_grid_loadflow.scenarios import ieee9, three_bus
from power_grid_loadflow.ybus import branch_admittance_block, build_ybus


class TestModels(unittest.TestCase):
    def test_exactly_one_slack_required(self):
        with self.assertRaises(ValueError):
            Network("bad", 100.0, [Bus(1), Bus(2)])
        with self.assertRaises(ValueError):
            Network("bad", 100.0, [Bus(1, BusType.SLACK), Bus(2, BusType.SLACK)])

    def test_duplicate_bus_ids_rejected(self):
        with self.assertRaises(ValueError):
            Network("bad", 100.0, [Bus(1, BusType.SLACK), Bus(1)])

    def test_branch_unknown_bus_rejected(self):
        with self.assertRaises(ValueError):
            Network("bad", 100.0, [Bus(1, BusType.SLACK)], [Branch(1, 9, 0.01, 0.1)])

    def test_zero_impedance_branch_rejected(self):
        with self.assertRaises(ValueError):
            Branch(1, 2, 0.0, 0.0)

    def test_load_scale_does_not_mutate_original(self):
        net = ieee9()
        scaled = net.with_load_scale(2.0)
        self.assertAlmostEqual(net.total_load_mw, 315.0)
        self.assertAlmostEqual(scaled.total_load_mw, 630.0)

    def test_without_branch_does_not_mutate_original(self):
        net = ieee9()
        case = net.without_branch("4-5")
        self.assertTrue(all(b.in_service for b in net.branches))
        self.assertFalse(next(b for b in case.branches if b.name == "4-5").in_service)

    def test_connectivity(self):
        self.assertTrue(ieee9().is_connected())
        self.assertFalse(ieee9().without_branch("1-4").is_connected())


class TestYbus(unittest.TestCase):
    def test_symmetric_without_tap_or_shift(self):
        ybus = build_ybus(ieee9())
        np.testing.assert_allclose(ybus, ybus.T, atol=1e-12)

    def test_row_sum_equals_shunt_charging(self):
        # For a plain pi branch the off-diagonals cancel the series part of
        # the diagonal, leaving j*b/2 contributions from incident branches.
        net = ieee9()
        ybus = build_ybus(net)
        idx = net.index
        expected = np.zeros(len(net.buses), dtype=complex)
        for br in net.branches:
            expected[idx[br.from_bus]] += 0.5j * br.b_pu
            expected[idx[br.to_bus]] += 0.5j * br.b_pu
        np.testing.assert_allclose(ybus.sum(axis=1), expected, atol=1e-12)

    def test_tap_block(self):
        br = Branch(1, 2, 0.0, 0.04, tap_ratio=1.02)
        y_ff, y_ft, y_tf, y_tt = branch_admittance_block(br)
        ys = 1 / 0.04j
        self.assertAlmostEqual(y_tt, ys)
        self.assertAlmostEqual(y_ff, ys / 1.02**2)
        self.assertAlmostEqual(y_ft, -ys / 1.02)
        self.assertAlmostEqual(y_tf, -ys / 1.02)

    def test_out_of_service_branch_excluded(self):
        net = three_bus().without_branch("1-3")
        ybus = build_ybus(net)
        self.assertEqual(ybus[net.index[1], net.index[3]], 0.0)


if __name__ == "__main__":
    unittest.main()
