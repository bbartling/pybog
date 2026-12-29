# T6 — `AIBench.LeadLagPumps` (novel)

## Interface

| Direction | Name | Type |
|-----------|------|------|
| Input | `uEna` | Boolean |
| Input | `uFau1`, `uFau2` | Boolean | Pump faults (true = faulted) |
| Output | `yPum1`, `yPum2` | Boolean |

## Behavior

When enabled, run **exactly one** healthy lead pump:

- Alternate which pump is lead every **604800 s** of enabled runtime.
- If lead faults, switch to the other immediately.
- If both faulted, `yPum1 = yPum2 = false`.

No Buildings library reference sequence (benchmark novelty).

Suggested CDL blocks: `Logical.TimerAccumulating`, `Logical.Not`, `Logical.And`, `Logical.Switch`, `Integers.Switch` or routing.

## Simulation bench

- Class: `AIBench.T6LeadLagPumpsBench`
- `stopTime`: 1200 s (scaled week alternation via parameter `kLeadInterval=120` s in bench only for scoring)
- Seed: `0xA1B006`

**Bench note:** Reference and bench use `parameter Real leadInterval=120` s instead of 604800 s so CI simulations finish; contestants must use **604800 s** in their block parameters. Bench compares with reference using the same interval parameter wired into both.

## Scoring tolerances (S4)

| Signal | Metric | Pass |
|--------|--------|------|
| `yPum1`, `yPum2` | Discrete agreement | ≥ 99% each |
| XOR lead | Exactly one true when enabled & healthy | ≥ 99% of enabled steps |