"""Compare margin estimates with the real time left on each bearing.

Usage: python validate.py            tuning bearings only
       python validate.py --held-out also the held-out bearing
"""

import sys

import numpy as np
import pandas as pd

import health

STEP_MIN = 1  # make one estimate per minute


def evaluate(name: str, tuning_lives: list[float]) -> dict:
    run = health.load_features(name)
    end = run["minutes"].iloc[-1]
    rows, checks = [], 0
    for now in np.arange(health.BASELINE_END_MIN, end, STEP_MIN):
        result = health.assess(run, now)
        checks += 1
        if result.margin is None:
            continue
        m, actual = result.margin, end - now
        rows.append({
            "error": abs(m.estimate - actual),
            "inside": m.low <= actual <= m.high,
            # Age-only model: a bearing lasts as long as the tuning average.
            "age_error": abs(max(np.mean(tuning_lives) - now, 0) - actual),
        })
    table = pd.DataFrame(rows, columns=["error", "inside", "age_error"])
    # Warning times use every recording. They only count from when the status
    # stays raised until the end of the test.
    final = health.assess(run, end)
    history = health.add_status(health.add_vibration(run), final.baseline)
    last_healthy = history.loc[history["status"] == "healthy", "minutes"].max()
    raised = history["status"].isin(["watch", "act"])
    raised_early = (raised & (history["minutes"] < last_healthy)).sum()
    return {
        "bearing": name,
        "life_min": end,
        "estimates": len(table),
        "share_of_time_estimated": len(table) / checks,
        "mean_error_min": table["error"].mean(),
        "share_inside_range": table["inside"].mean(),
        "age_only_error_min": table["age_error"].mean(),
        "lasting_raised_min_before_end": end - last_healthy,
        "lasting_act_min_before_end": final.act_minutes,
        "raised_then_healthy_min": raised_early * health.RECORDING_INTERVAL_MIN,
    }


def main() -> None:
    names = list(health.TUNING_BEARINGS)
    lives = {n: health.load_features(n)["minutes"].iloc[-1] for n in names}
    results = []
    for name in names:
        # Tuning bearings are scored against the other tuning bearing's life.
        results.append(evaluate(name, [life for n, life in lives.items() if n != name]))
    if "--held-out" in sys.argv:
        for name in health.HELD_OUT_BEARINGS:
            results.append(evaluate(name, list(lives.values())))
    print(pd.DataFrame(results).set_index("bearing").T.round(2).to_string())


if __name__ == "__main__":
    main()
