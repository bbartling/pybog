# T3 — `AIBench.DuctStaticTrimRespond`

## Interface

| Direction | Name | Type | Notes |
|-----------|------|------|-------|
| Input | `uDevSta` | Boolean | Fan proven on |
| Input | `nReq` | Integer | Zone pressure requests (count) |
| Output | `ySet` | Real | Pa |

## Behavior (G36-style trim & respond)

Parameters:

| Parameter | Value |
|-----------|-------|
| Initial setpoint | 125 Pa |
| Minimum | 25 Pa |
| Maximum | 375 Pa |
| Delay after `uDevSta` true | 600 s |
| Sample / time step | 120 s |
| Ignore requests | 2 |
| Trim | −12 Pa per step when not responding |
| Respond | +15 Pa per excess request |
| Max respond per step | +32 Pa |

Reset setpoint to initial when `uDevSta` is false.

Implement with CDL elementary blocks; logic matches `Buildings.Controls.OBC.ASHRAE.G36.Generic.TrimAndRespond` (Section 5.1.13 style duct static reset).

## Simulation bench

- Class: `AIBench.T3DuctStaticTrimRespondBench`
- `stopTime`: 10800 s, `numberOfIntervals`: 1080
- Seeds: `0xA1B003`

## Scoring tolerances (S4)

| Signal | Metric | Pass |
|--------|--------|------|
| `ySet` | NRMSE | ≤ 0.02 (span = 375−25 Pa) |
| `ySet` | Max abs error | ≤ 5 Pa |