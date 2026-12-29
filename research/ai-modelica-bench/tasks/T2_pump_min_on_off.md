# T2 — `AIBench.PumpMinOnOff`

## Interface

| Direction | Name | Type |
|-----------|------|------|
| Input | `uReq` | Boolean |
| Output | `yPum` | Boolean |

## Behavior

Follow `uReq` with minimum on time **300 s** and minimum off time **180 s**.

Reference CDL pattern: `Buildings.Controls.OBC.CDL.Logical.TrueFalseHold` (`trueHoldDuration=300`, `falseHoldDuration=180`).

## Simulation bench

- Class: `AIBench.T2PumpMinOnOffBench`
- `stopTime`: 3600 s, `numberOfIntervals`: 360
- Input `uReq`: seed `0xA1B002` trajectory in `bench/trajectories.py`

## Scoring tolerances (S4)

| Signal | Metric | Pass |
|--------|--------|------|
| `yPum` | Discrete agreement | ≥ 99% of steps; edge timing error ≤ 30 s |