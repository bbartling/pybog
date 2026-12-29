**Scope refresh (`develop` @ 3f96d73 + open fix PR)**

**Still open:** massive Workbench batch must fail closed when inputs are dropped/invalid and must print audited ord handles (repro in body @ e86a6e6).

**In flight:** [#153](https://github.com/bbartling/pybog/pull/153) — inventory-backed `massive_batch_inventory.json`, normalized receipts, `build_massive_wb_batch.py` hardening; CI green on required tests.

**Not this issue:** timer/normalized-graph work is #125 / [#154](https://github.com/bbartling/pybog/pull/154).

Close when #153 is on `develop`.