"""Unit tests for the compound_interest library."""

import math
import unittest
from unittest.mock import MagicMock, patch

from app import _handle_calculate_payload
from compound_interest import (
    calculate_compound_interest,
    format_breakdown_table,
    format_result,
)
from pinger import normalize_health_url, ping_once, run_pinger


class TestCompoundInterestCalculator(unittest.TestCase):
    def test_case_1_lump_sum_monthly(self) -> None:
        """Lump sum only: P=1000, r=5%, monthly compounding, t=10 years."""
        result = calculate_compound_interest(
            principal=1000.0,
            annual_rate=0.05,
            compounding_frequency="monthly",
            years=10,
        )
        # A = 1000 * (1 + 0.05/12)^(12*10) = 1647.00949769028
        expected_balance = 1000.0 * (1.0 + 0.05 / 12.0) ** 120
        self.assertAlmostEqual(result.final_balance, expected_balance, places=6)
        self.assertAlmostEqual(result.final_balance, 1647.01, places=2)
        self.assertAlmostEqual(result.total_contributions, 0.0, places=6)
        self.assertAlmostEqual(result.total_interest, expected_balance - 1000.0, places=6)
        self.assertIsNone(result.breakdown)

    def test_case_2_recurring_end_of_period_contributions(self) -> None:
        """Ordinary annuity: P=1000, r=6%, monthly compounding, $100/mo at end, t=5 years."""
        result = calculate_compound_interest(
            principal=1000.0,
            annual_rate=0.06,
            compounding_frequency="monthly",
            years=5,
            contribution=100.0,
            contribution_frequency="matching",
            contribution_timing="end",
            include_breakdown=True,
        )
        i = 0.06 / 12.0
        n_periods = 60
        expected_balance = 1000.0 * (1.0 + i) ** n_periods + 100.0 * (
            ((1.0 + i) ** n_periods - 1.0) / i
        )
        self.assertAlmostEqual(result.final_balance, expected_balance, places=6)
        self.assertAlmostEqual(result.final_balance, 8325.85, places=2)
        self.assertAlmostEqual(result.total_contributions, 6000.0, places=6)
        self.assertAlmostEqual(result.total_interest, expected_balance - 7000.0, places=6)

        assert result.breakdown is not None
        self.assertEqual(len(result.breakdown), 5)
        self.assertEqual([row.year for row in result.breakdown], [1, 2, 3, 4, 5])
        self.assertAlmostEqual(
            sum(row.contributions for row in result.breakdown),
            result.total_contributions,
            places=6,
        )
        self.assertAlmostEqual(
            sum(row.interest_earned for row in result.breakdown),
            result.total_interest,
            places=6,
        )
        self.assertAlmostEqual(result.breakdown[-1].ending_balance, result.final_balance, places=6)

    def test_case_3_start_of_period_and_fractional_years(self) -> None:
        """Annuity due + fractional years: P=5000, r=4%, quarterly, $250/qtr at start, t=2.5 years."""
        result = calculate_compound_interest(
            principal=5000.0,
            annual_rate=0.04,
            compounding_frequency="quarterly",
            years=2.5,
            contribution=250.0,
            contribution_frequency="matching",
            contribution_timing="start",
            include_breakdown=True,
        )
        i = 0.04 / 4.0
        n_periods = 10  # 2.5 years * 4 quarters/year
        expected_balance = (
            5000.0 * (1.0 + i) ** n_periods
            + 250.0 * (((1.0 + i) ** n_periods - 1.0) / i) * (1.0 + i)
        )
        self.assertAlmostEqual(result.final_balance, expected_balance, places=6)
        self.assertAlmostEqual(result.final_balance, 8164.82, places=2)
        self.assertAlmostEqual(result.total_contributions, 2500.0, places=6)
        self.assertAlmostEqual(result.total_interest, expected_balance - 7500.0, places=6)

        assert result.breakdown is not None
        self.assertEqual([row.year for row in result.breakdown], [1, 2, 2.5])
        self.assertAlmostEqual(result.breakdown[-1].contributions, 500.0, places=6)

    def test_case_4_zero_interest_rate(self) -> None:
        """Zero interest rate: P=2000, r=0%, $150/mo, t=3 years -> $7,400.00 and $0 interest."""
        result = calculate_compound_interest(
            principal=2000.0,
            annual_rate=0.0,
            compounding_frequency="annually",
            years=3,
            contribution=150.0,
            contribution_frequency="monthly",
            contribution_timing="end",
        )
        self.assertAlmostEqual(result.final_balance, 7400.0, places=6)
        self.assertAlmostEqual(result.total_contributions, 5400.0, places=6)
        self.assertAlmostEqual(result.total_interest, 0.0, places=6)

    def test_case_5_daily_compounding_with_monthly_contributions(self) -> None:
        """Cross-frequency: P=10000, r=4.5% daily compounding, $200/mo end, t=2 years."""
        result = calculate_compound_interest(
            principal=10000.0,
            annual_rate=0.045,
            compounding_frequency="daily",
            years=2,
            contribution=200.0,
            contribution_frequency="monthly",
            contribution_timing="end",
            include_breakdown=True,
        )
        # Effective monthly factor from daily compounding: (1 + 0.045/365)^(365/12) - 1
        monthly_factor = (1.0 + 0.045 / 365.0) ** (365.0 / 12.0)
        monthly_rate = monthly_factor - 1.0
        expected_balance = 10000.0 * (1.0 + 0.045 / 365.0) ** 730 + 200.0 * (
            (monthly_factor**24 - 1.0) / monthly_rate
        )
        self.assertAlmostEqual(result.final_balance, expected_balance, places=6)
        self.assertAlmostEqual(result.total_contributions, 4800.0, places=6)
        self.assertAlmostEqual(result.total_interest, expected_balance - 14800.0, places=6)

    def test_zero_years(self) -> None:
        result = calculate_compound_interest(
            principal=1500.0,
            annual_rate=0.07,
            compounding_frequency="monthly",
            years=0,
            contribution=100.0,
            include_breakdown=True,
        )
        self.assertEqual(result.final_balance, 1500.0)
        self.assertEqual(result.total_contributions, 0.0)
        self.assertEqual(result.total_interest, 0.0)
        self.assertEqual(result.breakdown, ())

    def test_input_validation(self) -> None:
        with self.assertRaises(ValueError):
            calculate_compound_interest(principal=-100, annual_rate=0.05)
        with self.assertRaises(ValueError):
            calculate_compound_interest(principal=1000, annual_rate=-0.01)
        with self.assertRaises(ValueError):
            calculate_compound_interest(principal=1000, annual_rate=0.05, years=-1)
        with self.assertRaises(ValueError):
            calculate_compound_interest(principal=1000, annual_rate=0.05, contribution=-50)
        with self.assertRaises(ValueError):
            calculate_compound_interest(
                principal=1000, annual_rate=0.05, compounding_frequency="weekly"  # type: ignore[arg-type]
            )
        with self.assertRaises(ValueError):
            calculate_compound_interest(
                principal=1000, annual_rate=0.05, contribution_frequency="hourly"  # type: ignore[arg-type]
            )
        with self.assertRaises(ValueError):
            calculate_compound_interest(
                principal=1000, annual_rate=0.05, contribution_timing="middle"  # type: ignore[arg-type]
            )
        with self.assertRaises(ValueError):
            calculate_compound_interest(principal=math.nan, annual_rate=0.05)
        with self.assertRaises(ValueError):
            calculate_compound_interest(principal=math.inf, annual_rate=0.05)
        with self.assertRaises(TypeError):
            calculate_compound_interest(principal=True, annual_rate=0.05)  # type: ignore[arg-type]

    def test_formatting_helpers(self) -> None:
        result = calculate_compound_interest(
            principal=1000.0,
            annual_rate=0.05,
            compounding_frequency="annually",
            years=2,
            contribution=100.0,
            include_breakdown=True,
        )
        formatted = format_result(result)
        self.assertIn("Final Balance:       $1,307.50", formatted)
        self.assertIn("Total Interest:      $107.50", formatted)
        self.assertIn("Start Balance", formatted)
        assert result.breakdown is not None
        table = format_breakdown_table(result.breakdown)
        self.assertIn("1", table)
        self.assertIn("2", table)

    def test_api_payload_handler(self) -> None:
        data = _handle_calculate_payload(
            {
                "principal": 1000,
                "annual_rate": 0.05,
                "compounding_frequency": "monthly",
                "years": 10,
                "include_breakdown": True,
            }
        )
        self.assertAlmostEqual(data["final_balance"], 1647.01, places=2)
        self.assertEqual(len(data["breakdown"]), 10)

    def test_pinger_url_normalization_and_validation(self) -> None:
        self.assertEqual(
            normalize_health_url("https://my-app.onrender.com"),
            "https://my-app.onrender.com/healthz",
        )
        self.assertEqual(
            normalize_health_url("https://my-app.onrender.com/healthz"),
            "https://my-app.onrender.com/healthz",
        )
        with self.assertRaises(ValueError):
            normalize_health_url("not-a-url")
        with self.assertRaises(ValueError):
            run_pinger("https://my-app.onrender.com", interval_seconds=0, once=True)

    @patch("pinger.urlopen")
    def test_pinger_once_success(self, mock_urlopen: MagicMock) -> None:
        mock_resp = MagicMock()
        mock_resp.status = 200
        mock_resp.__enter__.return_value = mock_resp
        mock_urlopen.return_value = mock_resp

        ok, msg = ping_once("https://my-app.onrender.com")
        self.assertTrue(ok)
        self.assertIn("HTTP 200", msg)


if __name__ == "__main__":
    unittest.main()
