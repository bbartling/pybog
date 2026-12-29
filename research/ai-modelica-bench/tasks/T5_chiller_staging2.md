# T5 — `AIBench.ChillerStaging2`

## Interface

| Direction | Name | Type | Range |
|-----------|------|------|--------|
| Input | `uPlr` | Real | Plant PLR vs current stage capacity |
| Input | `uEna` | Boolean | Plant enabled |
| Output | `ySta` | Integer | 0…2 |

## Behavior

- `ySta = 0` when `uEna` is false.
- On enable: `ySta = 1`.
- Stage up to 2 when `uPlr > 0.9` for **900 s** continuously.
- Stage down to 1 when `uPlr < 0.4` for **900 s** (minimum stage 1 while enabled).
- After any stage change, hold new stage for **900 s** before another change.

Reference CDL patterns: `Logical.Timer`, `Logical.Latch`, `Integers.Switch`, `Reals.GreaterThreshold`, G36 chiller staging hold semantics.

## Simulation bench

- Class: `AIBench.T5ChillerStaging2Bench`
- `stopTime`: 14400 s, `numberOfIntervals`: 1440
- Seed: `0xA1B005`

## Scoring tolerances (S4)

| Signal | Metric | Pass |
|--------|--------|------|
| `ySta` | Discrete agreement | ≥ 98%; timing error ≤ 60 s on changes |