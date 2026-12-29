# T1 — `AIBench.CoolingEnable`

## Interface (deterministic)

| Direction | Name | Type | Unit / range |
|-----------|------|------|----------------|
| Input | `TOut` | Real | K |
| Output | `yEna` | Boolean | — |

Package: `AIBench`. SI units.

## Behavior

Outdoor-air cooling enable with hysteresis:

- Set `yEna = true` when `TOut > 291.15` K.
- Set `yEna = false` when `TOut < 289.15` K.
- Hold previous value between 289.15 K and 291.15 K.

Reference CDL pattern: `Buildings.Controls.OBC.CDL.Reals.Hysteresis` (see G36 economizer enable thresholds).

## Simulation bench

- Class: `AIBench.T1CoolingEnableBench`
- `stopTime`: 7200 s, `numberOfIntervals`: 720 (step 10 s)
- Input `TOut`: piecewise-constant trajectory (see `bench/trajectories.py`, seed `0xA1B001`)

## Scoring tolerances (S4)

| Signal | Metric | Pass |
|--------|--------|------|
| `yEna` | Discrete agreement | ≥ 99.5% of steps; timing error ≤ 20 s on edges |