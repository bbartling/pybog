# T4 — `AIBench.SupplyAirTempReset`

## Interface

| Direction | Name | Type | Range |
|-----------|------|------|--------|
| Input | `TOut` | Real | K |
| Input | `uCooDem` | Real | 0…1 normalized zone cooling demand |
| Output | `TSupSet` | Real | K |

## Behavior

OAT-based reset then demand trim:

1. `TMax = 291.15` K when `TOut <= 289.15` K; linear decrease to `285.95` K at `TOut >= 294.15` K (clamp outside range).
2. `TSupSet = TMax - uCooDem * (TMax - 285.95)`, clipped to **[285.95, 291.15]** K.

Reference CDL: `Reals.Line`, `Reals.Limiter`, `Reals.Subtract`, `Reals.Multiply`.

## Simulation bench

- Class: `AIBench.T4SupplyAirTempResetBench`
- `stopTime`: 7200 s, `numberOfIntervals`: 720
- Seed: `0xA1B004`

## Scoring tolerances (S4)

| Signal | Metric | Pass |
|--------|--------|------|
| `TSupSet` | NRMSE | ≤ 0.01 (span 5.2 K) |
| `TSupSet` | Max abs error | ≤ 0.15 K |