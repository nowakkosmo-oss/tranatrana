"""Tests for health.py. The signals here are SIMULATED, only used to check the maths.

Run with: python -m unittest
"""

import unittest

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


if __name__ == "__main__":
    unittest.main()
