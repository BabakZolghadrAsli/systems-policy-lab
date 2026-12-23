"""Numerical tests for the conceptual carbon bathtub."""

import unittest

from models.carbon_bathtub import simulate


class CarbonBathtubTests(unittest.TestCase):
    def test_equilibrium(self):
        rows = simulate(initial_carbon=100, baseline_emissions=1,
                        removal_constant=0.01, target_reduction=0)
        for row in rows:
            self.assertAlmostEqual(row["carbon"], 100)
            self.assertAlmostEqual(row["net_accumulation"], 0)

    def test_no_removal(self):
        rows = simulate(start_year=2025, end_year=2035,
                        initial_carbon=0, baseline_emissions=4,
                        removal_constant=0, target_reduction=0)
        self.assertAlmostEqual(rows[-1]["carbon"], 40)

    def test_policy_timing(self):
        rows = simulate(start_year=2025, end_year=2050,
                        policy_start=2030, target_reduction=0.8,
                        transition_years=20)
        by_year = {row["year"]: row for row in rows}
        self.assertAlmostEqual(by_year[2029]["emissions"], 4)
        self.assertAlmostEqual(by_year[2030]["emissions"], 4)
        self.assertAlmostEqual(by_year[2040]["emissions"], 2.4)
        self.assertAlmostEqual(by_year[2050]["emissions"], 0.8)

    def test_instant_policy(self):
        rows = simulate(policy_start=2025, transition_years=0,
                        target_reduction=1)
        self.assertAlmostEqual(rows[0]["emissions"], 0)
        self.assertAlmostEqual(rows[1]["carbon"], 99)

    def test_mass_balance(self):
        for row in simulate():
            expected = 100 + row["cumulative_emissions"] - row["cumulative_removals"]
            self.assertAlmostEqual(row["carbon"], expected)

    def test_policy_reduces_stock(self):
        baseline = simulate(target_reduction=0)
        policy = simulate()
        self.assertLess(policy[-1]["carbon"], baseline[-1]["carbon"])

    def test_invalid_inputs(self):
        for kwargs in (
            {"end_year": 2025},
            {"target_reduction": 1.1},
            {"transition_years": -1},
            {"removal_constant": 1.1},
            {"initial_carbon": float("nan")},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                simulate(**kwargs)


if __name__ == "__main__":
    unittest.main()
