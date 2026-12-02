"""Exercise annual-only reconciliation failures with small synthetic populations."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from analyze_year import validate_annual_results


class AnnualAnalysisTests(unittest.TestCase):
    def setUp(self):
        # One flight in each month: ten eligible, one cancelled, one unknown arrival.
        self.overview = dict(scheduled_flights=12, cancelled_flights=1, diverted_flights=0,
                             eligible_arrivals=10, on_time_arrivals=7, delayed_arrivals=3,
                             median_delayed_arrival_minutes=30, p90_delayed_arrival_minutes=80)
        self.quality = dict(summary_counts={
            "scheduled_flight_count": 12, "cancelled_flight_count": 1, "diverted_flight_count": 0,
            "eligible_arrival_count": 10, "on_time_arrival_count": 7, "delayed_arrival_count": 3},
            date_count=12, non_cancelled_non_diverted_missing_arrival_outcomes=1,
            median_delayed_arrival_minutes=30, p90_delayed_arrival_minutes=80)
        months = []
        for i in range(12):
            months.append(dict(scheduled_flights=1, cancelled_flights=int(i == 10),
                               diverted_flights=0, eligible_arrivals=int(i < 10),
                               on_time_arrivals=int(i < 7), delayed_arrivals=int(7 <= i < 10)))
        self.results = {"overview": [self.overview], "monthly": months, "daily": deepcopy(months),
            "delay_causes": [dict(reported_delay_minutes=140, share_of_reported_minutes=1.0)],
            "delay_severity": [dict(eligible_arrivals=10, delayed_arrivals=3)],
            "cause_coverage": [dict(delayed_arrivals=3, delayed_arrivals_with_complete_causes=3,
                delayed_arrivals_without_complete_causes=0, reported_category_minutes=140)]}
        for group in ["airlines", "origins", "routes", "departure_windows"]:
            self.results[group] = [deepcopy(self.overview)]

    def test_unknown_arrival_is_preserved_in_scheduled_population(self):
        validate_annual_results(self.results, self.quality, 140)
        self.quality["non_cancelled_non_diverted_missing_arrival_outcomes"] = 0
        with self.assertRaisesRegex(ValueError, "outcomes"):
            validate_annual_results(self.results, self.quality, 140)

    def test_wrong_monthly_distribution_cannot_pass_on_annual_total_alone(self):
        self.results["monthly"][0]["scheduled_flights"] += 1
        with self.assertRaisesRegex(ValueError, "Monthly totals"):
            validate_annual_results(self.results, self.quality, 140)

    def test_source_attribution_minutes_must_reconcile_independently(self):
        with self.assertRaisesRegex(ValueError, "typed monthly sources"):
            validate_annual_results(self.results, self.quality, 141)

    def test_quantiles_must_match_flight_level_acceptance(self):
        self.overview["p90_delayed_arrival_minutes"] = 70
        with self.assertRaisesRegex(ValueError, "quantile"):
            validate_annual_results(self.results, self.quality, 140)


if __name__ == "__main__":
    unittest.main()
