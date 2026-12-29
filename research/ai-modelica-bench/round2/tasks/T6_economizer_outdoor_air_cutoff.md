# T6 — `AIBenchR2.EconomizerOutdoorAirCutoff`

**Intent:** Report the **outdoor-air dry-bulb economizer cutoff** for ASHRAE 90.1 **fixed dry-bulb** high-limit control in climate **4A** (G36 **Generic.AirEconomizerHighLimits**).

**Forbidden:** G36 package instantiation.

## Interface

| Direction | Name | Type |
|-----------|------|------|
| Output | `TCut` | Real (K) |

No inputs (climate and control type are parameters).

## Parameters

| Parameter | Value |
|-----------|-------|
| `eneStd` | ASHRAE 90.1 |
| `ecoHigLimCon` | Fixed dry bulb |
| `ashCliZon` | ASHRAE climate zone 4A |

## Bench

- `AIBenchR2.T6EconomizerOutdoorAirCutoffBench`, stop 60 s, 6 intervals (constant output)

## Scoring

`TCut`: NRMSE ≤ 0.001 (span 20 K), max abs ≤ 0.05 K.