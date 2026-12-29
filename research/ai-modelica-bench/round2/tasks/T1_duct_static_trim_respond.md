# T1 — `AIBenchR2.DuctStaticTrimRespond`

**Intent (paraphrased):** ASHRAE Guideline 36 duct static pressure **trim and respond** — periodically lower the setpoint when no zones need more pressure, and raise it when multiple zones request capacity. Aligns with G36 **Generic.TrimAndRespond** (supply fan / static reset family; see Buildings v14 help for `Buildings.Controls.OBC.ASHRAE.G36.Generic.TrimAndRespond`).

**Forbidden:** instantiating `Buildings.Controls.OBC.ASHRAE.G36` or copying its source.

## Interface

| Direction | Name | Type | Notes |
|-----------|------|------|-------|
| Input | `uDevSta` | Boolean | Device proved on |
| Input | `nReq` | Integer | Count of active pressure requests |
| Output | `ySet` | Real | Static pressure setpoint (Pa) |

## Parameters (`final` on your block)

| Parameter | Value |
|-----------|-------|
| Initial setpoint | 120 |
| Minimum | 37 |
| Maximum | 370 |
| Delay after device on | 300 s |
| Sample period | 120 s |
| Ignored requests | 2 |
| Trim amount | −10 |
| Respond amount | +15 |
| Max respond per step | 37 |
| Hold option | `have_hol=false` |

Implement with CDL elementary blocks only.

## Bench

- Class: `AIBenchR2.T1DuctStaticTrimRespondBench`
- `stopTime` 10800 s, `numberOfIntervals` 1080
- Seed `0xA1B2001` (see organizer harness)

## Scoring (S4)

| Signal | Pass |
|--------|------|
| `ySet` | NRMSE ≤ 0.02 (span 333), max abs ≤ 5 Pa |