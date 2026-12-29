# T3 — `AIBenchR2.SetpointTimeSuppression`

**Intent:** After a **setpoint change**, suppress related control action until a temperature-proportional timer elapses (G36 **Generic.TimeSuppression**, used with trim-and-respond resets).

**Forbidden:** G36 package instantiation.

## Interface

| Direction | Name | Type |
|-----------|------|------|
| Input | `TSet` | Real (K) |
| Input | `TZon` | Real (K) |
| Output | `yAftSup` | Boolean (true when change suppressed period finished) |

## Parameters

| Parameter | Value |
|-----------|-------|
| `chaRat` | 540 s/K |
| `maxTim` | 1800 s |
| `samplePeriod` | 120 s |
| `dTHys` | 0.25 K |

## Bench

- `AIBenchR2.T3SetpointTimeSuppressionBench`, stop 5400 s, 540 intervals, seed `0xA1B2003`

## Scoring

`yAftSup`: discrete agreement ≥ 98%, edge timing ≤ 180 s.