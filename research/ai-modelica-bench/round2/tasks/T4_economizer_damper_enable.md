# T4 — `AIBenchR2.EconomizerDamperEnable`

**Intent:** Multi-zone VAV **economizer enable/disable** from outdoor air temperature versus cutoffs, freeze stage, and supply fan status; outputs adjusted outdoor/return damper limits (G36 **AHUs.MultiZone.VAV.Economizers.Subsequences.Enable**, temperature-only mode).

**Forbidden:** G36 package instantiation.

## Interface

| Direction | Name | Type |
|-----------|------|------|
| Input | `TOut` | Real (K) |
| Input | `TOutCut` | Real (K) |
| Input | `uOutDam_min`, `uOutDam_max` | Real (0–1) |
| Input | `uRetDam_min`, `uRetDam_max`, `uRetDamPhy_max` | Real (0–1) |
| Input | `u1SupFan` | Boolean |
| Input | `uFreProSta` | Integer (0 = freeze protection disabled) |
| Output | `yOutDam_max`, `yRetDam_min`, `yRetDam_max` | Real (0–1) |

## Parameters

| Parameter | Value |
|-----------|-------|
| `use_enthalpy` | false |
| `delTOutHis` | 1 K |
| `retDamFulOpeTim` | 180 s |
| `disDel` | 15 s |

## Bench

- `AIBenchR2.T4EconomizerDamperEnableBench`, stop 7200 s, 720 intervals, seed `0xA1B2004`

## Scoring

Each real output: NRMSE ≤ 0.03, max abs ≤ 0.08.