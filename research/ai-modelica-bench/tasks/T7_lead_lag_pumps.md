# T7 — `AIBench.LeadLagPumps` (novel)

**Intent:** Rotating **lead/lag** chilled-water (or generic) pumps — **not** a G36 library template. Reference logic is documented in [`../reference/AIBench/LeadLagPumps.md`](../reference/AIBench/LeadLagPumps.md).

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

- `AIBench.T7LeadLagPumpsBench`, stop 1200 s, 120 intervals, seed `0xA1B2007`

## Scoring

`yPum1`, `yPum2`: agreement ≥ 99%, edge timing ≤ 5 s.