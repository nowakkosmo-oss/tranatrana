# Validation results

The method in `health.py` was tuned on `Bearing1_1` and `Bearing1_2` and committed (`b758d11`) before `Bearing1_3` was analysed. No setting was changed afterwards.

Reproduce with `python validate.py --held-out`.

| | Bearing1_1 (tuning) | Bearing1_2 (tuning) | **Bearing1_3 (held out)** |
|---|---|---|---|
| Bearing life | 467 min | 145 min | 396 min |
| Mean error of the margin estimate | 37 min | 3 min | **68 min** |
| Real value inside the estimated range | 79 % | 86 % | **0 %** |
| Mean error of an age-only model | 97 min | 322 min | **70 min** |
| Share of time with an estimate | 45 % | 7 % | 21 % |
| Lasting "watch" or "act" status before the end | 179 min | 7 min | 127 min |
| Lasting "act" status before the end | 61 min | 6 min | **102 min** |
| Raised status that went back to healthy | 13 min | 2 min | 2 min |

Estimates are made once per minute from minute 40. Both errors are measured only at times when the method gave an estimate. Warning times use every recording.

Correction: an earlier version checked the status once per minute, missed short breaks and reported 111 minutes of unbroken "act" for `Bearing1_3`. The method itself has not changed.

## What this shows

- **The warning worked on the held-out bearing.** It first reached "act" 110 minutes before the end, and stayed there without interruption for the last 102 minutes.
- **The margin estimate did not work on the held-out bearing.** The real time left was never inside the range, and the error was about the same as for the age-only model.
- **Why:** vibration in `Bearing1_3` passed the assumed end level (3.1 g) long before the test ended, so the method often said that no time was left (33 of 75 estimates). All 75 ranges were too short, none too long. That is the safer direction, but it would mean replacing the bearing too early.
- **Warning time varies.** `Bearing1_2` gave only 6 minutes of "act".

## Limits

- One held-out bearing cannot show general accuracy.
- The tuning ranges look good partly because they were set on the same two bearings.
- `Bearing1_3` has now been seen. A new method must be tested on another bearing.
- The tests are accelerated lab runs. Field validation is needed before operational use.
