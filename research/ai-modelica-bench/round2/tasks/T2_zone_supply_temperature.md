# T2 — `AIBenchR2.ZoneSupplyTemperature`

**Intent:** Single-zone VAV **supply air temperature reset** from zone heating/cooling demand and setpoints (G36 **AHUs.SingleZone.VAV.SetPoints.SupplyTemperature**).

**Forbidden:** `Buildings.Controls.OBC.ASHRAE.G36` instances or source.

## Interface

| Direction | Name | Type |
|-----------|------|------|
| Input | `uHea` | Real (0–1) |
| Input | `uCoo` | Real (0–1) |
| Input | `THeaSet` | Real (K) |
| Input | `TCooSet` | Real (K) |
| Output | `TSupHeaEcoSet` | Real (K) |
| Output | `TSupCooSet` | Real (K) |

## Parameters

| Parameter | Value |
|-----------|-------|
| `TSup_max` | 303.15 K |
| `TSup_min` | 289.15 K |

(Deadband and map breakpoints use library defaults: `TSupDea_min` 294.15 K, `TSupDea_max` 297.15 K, `temPoiOne` 0.5, `temPoiTwo` 0.25, etc.)

## Bench

- `AIBenchR2.T2ZoneSupplyTemperatureBench`, stop 7200 s, 720 intervals, seed `0xA1B2002`

## Scoring

Both outputs: NRMSE ≤ 0.02 (span 14 K), max abs ≤ 0.35 K.