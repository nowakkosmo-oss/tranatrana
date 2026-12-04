"""Tests for health.py. The signals here are SIMULATED, only used to check the maths.

Run with: python -m unittest
"""

import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

import health


def simulated_run(minutes: int, failing: bool) -> pd.DataFrame:
    t = np.arange(0, minutes, health.RECORDING_INTERVAL_MIN)
    level = np.full(len(t), 0.4)
    if failing:
        level = 0.4 / np.clip(1 - np.maximum(t - 60, 0) / minutes, 0.05, 1)
    return pd.DataFrame({"minutes": t, "rms_h": level, "rms_v": level})


class HealthTest(unittest.TestCase):
    def test_sine_wave_features(self):
        t = np.arange(2560) / 2560
        features = health.signal_features(5 + 2 * np.sin(2 * np.pi * 10 * t))
        self.assertAlmostEqual(features["rms"], 2 / np.sqrt(2), places=6)
        self.assertAlmostEqual(features["kurtosis"], 1.5, places=6)
        self.assertAlmostEqual(features["peak"], 2, places=3)

    def test_steady_bearing_is_healthy_without_margin(self):
        result = health.assess(simulated_run(200, failing=False), 150)
        self.assertEqual(result.status, "healthy")
        self.assertIsNone(result.margin)

    def test_rising_vibration_gives_warning_and_margin(self):
        result = health.assess(simulated_run(200, failing=True), 190)
        self.assertEqual(result.status, "act")
        self.assertLess(result.margin.low, result.margin.estimate)
        self.assertLess(result.margin.estimate, result.margin.high)

    def test_no_status_before_baseline_is_ready(self):
        self.assertEqual(health.assess(simulated_run(200, failing=True), 20).status, "learning")

    def test_future_recordings_do_not_change_the_result(self):
        run = simulated_run(200, failing=True)
        self.assertEqual(health.assess(run, 150), health.assess(run[run["minutes"] <= 150], 150))

    def test_act_time_counts_only_the_current_period(self):
        history = pd.DataFrame({
            "minutes": [50, 51, 52, 53, 54, 55],
            "status": ["act", "act", "watch", "act", "act", "act"],
        })
        self.assertEqual(health.minutes_in_act(history), 2)
        self.assertIsNone(health.minutes_in_act(history.iloc[:3]))

    def test_recommendation_does_not_depend_on_the_margin(self):
        run = simulated_run(200, failing=True)
        with_margin = health.assess(run, 190)
        with patch("health.estimate_margin", return_value=None):
            without_margin = health.assess(run, 190)
        self.assertIsNotNone(with_margin.margin)
        self.assertEqual(with_margin.status, without_margin.status)
        self.assertEqual(with_margin.recommendation, without_margin.recommendation)


if __name__ == "__main__":
    unittest.main()
