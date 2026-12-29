# AI Modelica/CDL benchmark — results report

## Method

Six HVAC control tasks (T1–T6) are scored through a five-stage funnel: OpenModelica `checkModel`, CDL validation, bench simulation, behavioral equivalence vs reference trajectories, and pybog commissioning export.

## Threats to validity

- **Training contamination:** T1–T5 align with published G36/CDL patterns; T6 is novel.
- **Single-run variance:** One stochastic repair trace per model; no ensembling.
- **Tolerance choices:** Task specs define discrete agreement and NRMSE gates.
- **Simulation scale:** T6 uses shortened `leadInterval` in benches only.

## Summary table

| Task | Attempt | S1 | S2 | S3 | S4 | S5 |
|------|---------|----|----|----|----|-----|
| T1 | reference | pass | pass | pass | pass | pass |
| T2 | reference | pass | pass | pass | pass | fail |
| T3 | reference | pass | pass | pass | pass | fail |
| T4 | reference | pass | pass | pass | pass | pass |
| T5 | reference | pass | pass | pass | pass | fail |
| T6 | reference | pass | pass | pass | pass | fail |
| T1 | _example/attempt_0 | pass | pass | fail | skipped: no compiler | skipped: no compiler |
