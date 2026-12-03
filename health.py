"""Bearing health indicators for Machine Doctor.

Data flow: raw recordings -> features per recording -> health assessment.
All values come from real FEMTO / PRONOSTIA measurements, see docs/data.md.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

RAW_DIR = Path("data/raw/femto")
FEATURE_DIR = Path("data/features")

RECORDING_INTERVAL_MIN = 10 / 60  # one recording every 10 s, per the documentation

# Bearing name -> folder in the raw data. Roles are explained in docs/data.md.
TUNING_BEARINGS = {
    "Bearing1_1": "Learning_set/Bearing1_1",
    "Bearing1_2": "Learning_set/Bearing1_2",
}
HELD_OUT_BEARINGS = {"Bearing1_3": "Full_Test_Set/Bearing1_3"}

# Settings, chosen using the tuning bearings only.
RUN_IN_MIN = 10  # skip the first minutes, vibration settles after start
BASELINE_END_MIN = 40  # the healthy baseline is minutes 10 to 40
SMOOTH_RECORDINGS = 12  # trailing median over 2 minutes, ignores short spikes
WATCH_RATIO = 1.3  # vibration relative to baseline
ACT_RATIO = 2.0
TREND_WINDOW_MIN = 30  # history used to fit the trend
END_LEVEL = 3.1  # smoothed vibration (g) at the end of Bearing1_2, the lower of the two
# On the tuning bearings the raw trend was typically 1.8 times too long, and 80 % of
# the time between 1.1 and 3.75 times. Dividing by these gives estimate and range.
CORRECTION_LOW, CORRECTION_MID, CORRECTION_HIGH = 3.75, 1.8, 1.1


def signal_features(signal: np.ndarray) -> dict:
    """RMS, kurtosis and peak of one vibration signal, after removing its mean."""
    x = signal - signal.mean()
    variance = np.mean(x**2)
    return {
        "rms": np.sqrt(variance),
        "kurtosis": np.mean(x**4) / variance**2,  # about 3 for a healthy bearing
        "peak": np.abs(x).max(),
    }


def load_run(folder: Path) -> pd.DataFrame:
    """Read every recording in a bearing folder and return one row per recording."""
    files = sorted(Path(folder).glob("acc_*.csv"))
    if not files:
        raise FileNotFoundError(f"No acc_*.csv files in {folder}, see docs/data.md")

    rows = []
    for file in files:
        with open(file) as f:
            separator = ";" if ";" in f.readline() else ","
        data = pd.read_csv(file, header=None, sep=separator).to_numpy(float)
        # Time comes from the file number, not the clock columns: two recordings
        # in Bearing1_1 (2121 and 2122) have a wrong clock time.
        row = {"minutes": (int(file.stem.split("_")[1]) - 1) * RECORDING_INTERVAL_MIN}
        for axis, column in (("h", 4), ("v", 5)):
            for name, value in signal_features(data[:, column]).items():
                row[f"{name}_{axis}"] = value
        rows.append(row)

    return pd.DataFrame(rows)


def save_features(name: str, folder: str) -> Path:
    """Compute features from raw data and save them as a small CSV."""
    FEATURE_DIR.mkdir(parents=True, exist_ok=True)
    path = FEATURE_DIR / f"{name}.csv"
    load_run(RAW_DIR / folder).round(5).to_csv(path, index=False)
    return path


def load_features(name: str) -> pd.DataFrame:
    return pd.read_csv(FEATURE_DIR / f"{name}.csv")


def add_vibration(run: pd.DataFrame) -> pd.DataFrame:
    """Add total vibration (both directions) and a smoothed version.

    The smoothing only looks backwards, so later recordings never change
    an earlier value.
    """
    run = run.copy()
    run["vibration"] = np.hypot(run["rms_h"], run["rms_v"])
    run["smoothed"] = run["vibration"].rolling(SMOOTH_RECORDINGS, min_periods=1).median()
    return run


@dataclass
class Margin:
    """Estimated minutes until vibration reaches the end-of-test level."""

    low: float
    estimate: float
    high: float


@dataclass
class Assessment:
    status: str  # "learning", "healthy", "watch" or "act"
    vibration: float  # smoothed, in g
    baseline: float | None
    baseline_spread: float | None
    ratio: float | None  # vibration / baseline
    act_minutes: float | None  # time in "act" without interruption, None if not in "act"
    recommendation: str
    margin: Margin | None  # experimental, never used for status or recommendation


def estimate_margin(history: pd.DataFrame) -> Margin | None:
    """Rough time left until vibration reaches the end-of-test level.

    Wear accelerates, so we fit a straight line to 1 / vibration, which falls
    towards zero as a bearing fails. Returns None without a rising trend.
    """
    now = history["minutes"].iloc[-1]
    recent = history[history["minutes"] >= max(now - TREND_WINDOW_MIN, RUN_IN_MIN)]
    inverse = 1 / recent["smoothed"]
    slope, intercept = np.polyfit(recent["minutes"] - now, inverse, 1)
    if slope >= 0:  # vibration is not rising
        return None
    level = min(intercept, inverse.iloc[-1])
    raw = max((level - 1 / END_LEVEL) / -slope, 0)
    return Margin(raw / CORRECTION_LOW, raw / CORRECTION_MID, raw / CORRECTION_HIGH)


# Fixed rules: the advice depends only on the status, never on the margin.
RECOMMENDATIONS = {
    "learning": "Wait for the healthy baseline. No advice yet.",
    "healthy": "Keep the bearing in use. No replacement needed now.",
    "watch": "Keep running, check more often and plan an inspection at the next planned stop.",
    "act": "Inspect the bearing at the earliest safe stop and have a replacement ready.",
}


def add_status(history: pd.DataFrame, baseline: float) -> pd.DataFrame:
    """Add the ratio to baseline and the status of every recording."""
    history = history.copy()
    history["ratio"] = history["smoothed"] / baseline
    history["status"] = np.select(
        [
            history["minutes"] < BASELINE_END_MIN,
            history["ratio"] >= ACT_RATIO,
            history["ratio"] >= WATCH_RATIO,
        ],
        ["learning", "act", "watch"],
        default="healthy",
    )
    return history


def minutes_in_act(history: pd.DataFrame) -> float | None:
    """Minutes since the current, unbroken "act" period started."""
    if history["status"].iloc[-1] != "act":
        return None
    not_act = history.loc[history["status"] != "act", "minutes"]
    start = history.loc[history["minutes"] > not_act.iloc[-1], "minutes"].iloc[0]
    return history["minutes"].iloc[-1] - start


def assess(run: pd.DataFrame, now: float) -> Assessment:
    """Assess the bearing at time `now` (minutes), using only data up to then."""
    history = add_vibration(run[run["minutes"] <= now])
    vibration = history["smoothed"].iloc[-1]
    if now < BASELINE_END_MIN:
        return Assessment(
            "learning", vibration, None, None, None, None, RECOMMENDATIONS["learning"], None
        )

    healthy = history.loc[history["minutes"].between(RUN_IN_MIN, BASELINE_END_MIN), "vibration"]
    baseline = healthy.median()
    spread = 1.4826 * (healthy - baseline).abs().median()  # MAD, comparable to a std
    history = add_status(history, baseline)
    status = history["status"].iloc[-1]
    return Assessment(
        status=status,
        vibration=vibration,
        baseline=baseline,
        baseline_spread=spread,
        ratio=history["ratio"].iloc[-1],
        act_minutes=minutes_in_act(history),
        recommendation=RECOMMENDATIONS[status],
        margin=estimate_margin(history) if status != "healthy" else None,
    )
