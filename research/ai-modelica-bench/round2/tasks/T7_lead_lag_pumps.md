# T7 — `AIBenchR2.LeadLagPumps` (novel)

**Intent:** Rotating **lead/lag** chilled-water (or generic) pumps — **not** a G36 library template. Same engineering story as Round 1 T6; reference logic is documented in [`../reference/AIBenchR2/LeadLagPumps.md`](../reference/AIBenchR2/LeadLagPumps.md).

## Interface

| Direction | Name | Type |
|-----------|------|------|
| Input | `uEna` | Boolean |
| Input | `uFau1`, `uFau2` | Boolean (true = faulted) |
| Output | `yPum1`, `yPum2` | Boolean |

## Behavior

When enabled, run exactly one healthy pump; alternate lead every **604800 s** of enabled runtime; swap immediately on lead fault; both false if both faulted.

Parameter default: `leadInterval=604800` s. The scoring bench overrides `leadInterval=120` s on the instance (both reference and contestant).

## Bench

- `AIBenchR2.T7LeadLagPumpsBench`, stop 1200 s, 120 intervals, seed `0xA1B2007`

## Scoring

`yPum1`, `yPum2`: agreement ≥ 99%, edge timing ≤ 5 s.