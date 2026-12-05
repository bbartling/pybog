# OCE parity findings (draft for Ben)

Pinned **open-control-engine** commit: see `validation/pins.json`.  
These are **draft notes only** — not filed on Justin Scott’s repositories.

Harness fixes in PR `cursor/oce-harness-fixes-d7d3` (merged separately) addressed **adapter** issues: Dymola output grid `step_s`, boolean thresholding for compare outputs, CXF `nin` integer typing, and `k_1…k_n` flattening for `MultiSum` / `MultiAnd`. Cases that **pass** after those fixes are not listed here.

---

## 1. `lbnl.logical.and` — `Logical.And` + `Logical.Sources.Pulse`

| Field | Detail |
| --- | --- |
| **Case / block** | `and1` (`Buildings.Controls.OBC.CDL.Logical.And`), inputs from multiple `Pulse` sources |
| **Symptom** | `oce verify` **3/101** boolean mismatches on `and1.y` |
| **Expected vs got** | `t=1.5 s`: ref **false**, OCE **true**; `t=5.0 s`: ref **false**, OCE **true**; `t=6.0 s`: ref **false**, OCE **true** |
| **obc** | Pass (101/101) on same Dymola trace |
| **Harness ruled out** | CXF wiring and per-tick `equals` match hand-built step fixtures; grid `step_s=0.1` matches reference length |
| **Minimal repro** | `validation/cdl_documents/logical_validation_and.json` → generated CXF via `validation.harness.cdl_to_cxf` → vectors from `validation/references/CDL_Logical_Validation_And.txt`; observe `and1.y` at times above |

---

## 2. `lbnl.logical.xor` — `Logical.Xor` + `Pulse`

| Field | Detail |
| --- | --- |
| **Case / block** | `xor1` with pulsed Boolean inputs |
| **Symptom** | **8/101** mismatches on `xor1.y` (after grid fix) |
| **Expected vs got** (sample) | `t=0.75 s`: ref **false**, OCE **true**; `t=1.5 s`: ref **true**, OCE **false**; pattern repeats at period boundaries |
| **obc** | Pass (101/101) |
| **Harness ruled out** | Output grid `step_s=0.05` matches 101-point Dymola series; boolean decoding uses `>= 0.5` |
| **Minimal repro** | `validation/cdl_documents/logical_validation_xor.json` + `CDL_Logical_Validation_Xor.txt` |

---

## 3. `lbnl.logical.multi_and` — `Logical.MultiAnd` (`nin=2`, `mulAnd2`)

| Field | Detail |
| --- | --- |
| **Case / block** | `mulAnd2` (`nin=2`), inputs `booPul1`, `booPul2` |
| **Symptom** | **10/101** mismatches on `mulAnd2.y` |
| **Expected vs got** (sample) | `t=0.5 s`: ref **true**, OCE **false**; `t=2.0 s`: ref **false**, OCE **true** (alternating phase vs ref) |
| **obc** | Pass (101/101) |
| **Harness ruled out** | Subject loads after `nin` + `k_*` CXF fix; connectivity matches CDL JSON |
| **Minimal repro** | `validation/cdl_documents/logical_validation_multi_and.json` + `CDL_Logical_Validation_MultiAnd.txt` |

---

## 4. `lbnl.reals.integrator_reset` — `IntegratorWithReset` + `SampleTrigger`

| Field | Detail |
| --- | --- |
| **Case / block** | `intWitRes1` with `SampleTrigger` (`period=0.2`) and ramp `y_reset_in` |
| **Symptom** | **9/101** tolerance failures on `intWitRes1.y` |
| **Expected vs got** (sample) | `t=0.2 s`: ref ≈ **−1.0**, OCE ≈ **−2.2** (early reset to ramp); similar paired misses every 0.2 s |
| **obc / PyBog** | Same **reset-timing** class (max_err ≈ 1.15 at `t=0.2`); not a harness compare bug |
| **Harness ruled out** | Scalar `k` on integrator (not `k_1`); ports `u`, `trigger`, `y_reset_in` typed and wired |
| **Note for Justin** | Optional: confirm whether OCE `SampleTrigger` + `IntegratorWithReset` should follow Modelica event scheduling (reset on sample **after** period boundary) vs rising-edge at the grid point. PyBog/obc already match each other on early reset. |

---

## 5. `lbnl.logical.multi_or` — `Logical.MultiOr` (`nin=2`, `mulOr2`)

| Field | Detail |
| --- | --- |
| **Case / block** | `mulOr1`, `mulOr2`, `mulOr5` (`nin` = 1, 2, 5), pulse inputs `booPul1`..`booPul5` |
| **Symptom** | **32/303** mismatches across `mulOr1.y`, `mulOr2.y`, `mulOr5.y` (10/101 on `mulOr2.y` alone) |
| **obc / PyBog** | Pass (303/303) against the Dymola reference |
| **Note** | Same failure count and pulse-driven pattern as `multi_and` (finding 3); likely the shared `Logical.Sources.Pulse` phase, not `MultiOr` itself |
| **Minimal repro** | `validation/cdl_documents/logical_validation_multi_or.json` + `CDL_Logical_Validation_MultiOr.txt` |

---

## 6. `lbnl.reals.derivative` — `Reals.Derivative` (implicit vs explicit filter)

| Field | Detail |
| --- | --- |
| **Case / block** | `der1` (ramped `T`), `der2` (`k=2`, `T=0.1`), input `intWitRes.y` |
| **Symptom** | 548/2002 instants within the funnel at `dt = 0.01` |
| **Inputs ruled out** | `cos.y` and `intWitRes.y` each pass 1001/1001 vs obc |
| **obc / PyBog** | Explicit Euler; agree with each other exactly; max_err 0.0379 vs Dymola at `der2.y`, t = 0.1 s |
| **Note for Justin** | Optional: OCE discretizes the filter with implicit Euler (`first_order_filter_implicit`). Not a correctness bug, but it diverges from both the obc JS and the Dymola trace at small `T/dt`. |

---

## 7. Integer, rounding, and threshold rows — single-instant edges (likely no engine ticket)

| Field | Detail |
| --- | --- |
| **Cases** | `lbnl.reals.round`, `lbnl.conversions.{real_to_integer,boolean_to_integer}`, `lbnl.integers.{abs,add_parameter,max,min,multi_sum,greater_threshold,greater_equal_threshold,less_equal,less_threshold,less_equal_threshold}` |
| **Symptom** | 1–7 mismatches per row, each at a single instant |
| **Pattern** | Every miss sits where a ramp crosses an exact `k + 0.5` rounding boundary (e.g. `Integers.Max` at t = 0.4, 0.5, …: ref 0, 1, …; OCE 1, 2, …) or on a pulse edge at the end of a period (`BooleanToInteger` at t = 1, 2, 3, 4). OCE takes the post-event / exact-arithmetic value; the stored Dymola trace has the pre-event value or a float just below the boundary. |
| **obc / PyBog** | Pass; both harness comparators also accept the previous-step value at an instant |
| **Note** | Same event-instant class as findings 1–3. Exact `equals` expectations are used for Integer outputs because OCE rejects tolerance windows on Integer connectors. |

---

## Cases fixed on harness side (no OCE engine ticket)

| Case | Cause | Fix |
| --- | --- | --- |
| `lbnl.reals.greater` | `bool(1e-5)==True` in vectors | Boolean expects use `>= 0.5` |
| `lbnl.reals.sources.ramp`, `limit_slew`, `xor` (partial) | OCE `clock.step_s` used case `dt` instead of Dymola grid | `step_s = (t1−t0)/(n−1)` |
| `lbnl.reals.multisum` | CXF: `k` arrays + integer `nin` | Flatten `k_i`, `xsd:integer` for `nin` |