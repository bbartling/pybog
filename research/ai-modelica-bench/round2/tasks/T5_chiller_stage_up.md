# T5 — `AIBenchR2.ChillerStageUp`

**Intent:** Issue a **stage-up** pulse when a parallel chiller plant is enabled, the current stage is available, and load / CHW temperature / ΔP conditions justify adding capacity (G36 **Plants.Chillers.Staging.SetPoints.Subsequences.Up**).

**Forbidden:** G36 package instantiation.

## Interface

| Direction | Name | Type |
|-----------|------|------|
| Input | `uAvaCur` | Boolean |
| Input | `u` | Integer (active stage) |
| Input | `uOpe` | Real (current PLR) |
| Input | `uStaUp` | Real (next-stage threshold) |
| Input | `dpChiWatSet_local`, `dpChiWat_local` | Real (Pa) |
| Input | `TChiWatSupSet`, `TChiWatSup` | Real (K) |
| Input | `uPla` | Boolean (plant enabled) |
| Output | `yStaUp` | Boolean |

## Parameters

| Parameter | Value |
|-----------|-------|
| `have_WSE` | false |
| `have_serChi` | false |
| `have_senDpChiWatRemWir` | false |
| `effConTruDelay`, `faiSafTruDelay` | 900 s |

## Bench

- `AIBenchR2.T5ChillerStageUpBench`, stop 14400 s, 1440 intervals, seed `0xA1B2005`

## Scoring

`yStaUp`: agreement ≥ 97%, edge timing ≤ 120 s.