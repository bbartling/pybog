# LeadLagPumps reference (novel, T7)

This block is **not** wrapped from `Buildings.Controls.OBC.ASHRAE.G36`. It is the Round 1 lead/lag rotation sequence carried forward with a hand-checked CDL implementation in [`LeadLagPumps.mo`](LeadLagPumps.mo).

## Intent

When `uEna` is true, energize exactly one non-faulted pump. Alternate the lead pump every `leadInterval` seconds of enabled runtime. On lead fault, transfer lead to the healthy pump immediately. When both are faulted, both outputs are false.

## Bench scaling

The scoring harness passes `final leadInterval=120` s on **both** reference and contestant instances so simulations finish in CI. Contestants must declare the parameter default **604800** s (7 d) in source; only the bench overrides it.

## Verification

Logic was reviewed against the Round 1 spec and regression-simulated with the shared harness in Phase 1 (`results/trajectories/reference/T7.csv`).