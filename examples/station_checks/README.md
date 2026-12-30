# Station behavior checks (CDL → kitControl lowering)

Import into **Niagara 4 Workbench**, commission the folder(s), watch the listed points, and fill in the results tables. These checks do not validate PyBog offline simulation; they record how **stock kitControl** behaves on a station.

### Import options (both are safe for one station folder)

1. **`bogs/station_checks_all.bog`** (recommended) — all seven checks under `station_checks_all/`, disjoint component names, one shared handle space.
2. **Individual `bogs/<name>.bog` files** — import multiple files into the same parent folder (e.g. `BOG_TESTING`). Each file uses a **disjoint handle namespace** (`handle_base = index × 0x1000`) so `h:` ords do not collide across checks.

Regenerate archives (after changing the builder script):

```bash
python examples/station_checks/build_station_checks.py
```

Committed outputs live in `bogs/`.

### Live import result (parse check, not behavior)

| Date | Archive | Niagara | Application Director |
|------|---------|---------|----------------------|
| 2026-12-07 | `bogs/station_checks_all.bog` | 4.15 Workbench | **Silent** (no link or type errors on import / start) |

That import was of the archive as it was before `pid_scaling` was regenerated with three more loops (section A). `pid_scaling.bog` and `station_checks_all.bog` as committed now have not been imported yet; the other six files are unchanged.

**Checked on a station:** LoopPoint proportional and integral scaling and Direct action ([section A](#recorded-result-earlier-archive)).

**Still unverified on station:** LoopPoint `loopAction = reverse` and output limits as PyBog writes them (the regenerated section A), `resetIntegral` behavior, oneshot delay timing, `LeadLag` relative-time units, latch/select behavior, and the empty results tables below.

**Validation ladder (builder → pack pytest → BogCheck → optional live station check):** [docs/station-parse-check.md](../../docs/station-parse-check.md). After you fill the tables below, record whether a live parse check was run and pass/fail/unavailable.

**Why handles matter when importing multiple files:** [Lessons from the first station import](../../https://bbartling.github.io/pybog/build-verification.html#lessons-from-the-first-station-import) (`https://bbartling.github.io/pybog/build-verification.html`).

**PyBog mapping notes (no station names):**

| Topic | PyBog CDL lowering today |
|--------|---------------------------|
| PID `k`, `r`, `Ti` | `proportionalConstant = k / r`, `integralConstant = 60 / Ti` repeats per minute (`loop_point_properties` in `compose.py`; `pid_scaling` calls it) |
| PID `reverseActing` | `true` (the CDL default) writes `loopAction = reverse`; `false` leaves LoopPoint's stock Direct |
| PID `yMin`, `yMax` | `minimumOutput`, `maximumOutput`, unscaled (CDL default 0 to 1) |
| `SampleTrigger` | `add_cdl_sample_trigger` → `cdlSim:SampleTrigger` (**not** importable; `BogFolderBuilder.save()` refuses `cdlSim`) |
| `Logical.Latch` | Maps to `kitControl:BooleanLatch` (clock / `in` wiring differs from CDL; see mapping note in repo) |
| `BooleanSelect` | `inA`–`inC` are **StatusBoolean**; `select` is **StatusEnum** (same as `NumericSelect`). Index → letter order **UNVERIFIED** on station. |
| `LeadLagRuntime` outputs | `outA` used in `examples/lead_lag_runtime_block_playground.py` golden XML; if your module build differs, read output slot names on the block (**UNVERIFIED** on station). |

---

## A. `pid_scaling.bog`

**Purpose:** Show that a CDL PID lowered by PyBog runs like a stock `LoopPoint` set by hand: integral time units, loop action and output limits.

**Plant:** `sp = 15`, `cv = 20` as generated (CV above SP by 5). Every loop has `loopEnable` true and reads the same `sp` and `cv`.

| Block | Built from | Loop Action | `proportionalConstant` | `integralConstant` | Min / Max Output | Output point |
|-------|------------|-------------|------------------------|--------------------|------------------|--------------|
| `LoopPoint_Pybog_IC` | PyBog lowering of CDL `k = 1`, `Ti = 60 s`, `reverseActing = false`, `yMin = 0`, `yMax = 100` | Direct | 1.0 | `60 / Ti` = 1.0 | 0 / 100 | `out_pybog_integral` |
| `LoopPoint_Unit_IC` | set by hand (reference) | stock (Direct) | 1.0 | 1.0 | stock (0 / 100) | `out_unit_integral_ref` |
| `LoopPoint_Pybog_Reverse` | PyBog lowering of the same CDL with `reverseActing = true` (the CDL default) | Reverse | 1.0 | 1.0 | 0 / 100 | `out_pybog_reverse` |
| `LoopPoint_Swapped_Ref` | set by hand (reference): a stock Direct loop with `cv` linked to `setpoint` and `sp` to `controlledVariable` | stock (Direct) | 1.0 | 1.0 | stock (0 / 100) | `out_swapped_ref` |
| `LoopPoint_Pybog_Limit` | PyBog lowering of CDL `k = 1`, `Ti = 60 s`, `reverseActing = false` with the CDL default limits | Direct | 1.0 | 1.0 | 0 / 1 | `out_pybog_limit` |

`LoopPoint_Swapped_Ref` is the reference for Reverse action that does not use the Loop Action property: by the kitControl guide's formulas, a Direct loop with its two inputs exchanged computes the same output as a Reverse loop.

### Steps

1. Import `bogs/pid_scaling.bog`; enable the `pid_scaling_check` folder. Confirm `sp` and `cv` read 15 and 20.
2. On the property sheets, read **Loop Action** on `LoopPoint_Pybog_Reverse`, and **Minimum Output** / **Maximum Output** on `LoopPoint_Pybog_Limit`.
3. **Direct pair, CV above SP.** Leave `cv` at 20. Record `out_pybog_integral` and `out_unit_integral_ref` at about 0 s, 30 s and 60 s. Record `out_pybog_limit`, `out_pybog_reverse` and `out_swapped_ref` once.
4. **Reverse pair, CV below SP.** Set `cv` to 10. Record `out_pybog_reverse` and `out_swapped_ref` at about 0 s, 30 s and 60 s after the change. Record `out_pybog_limit` once.

### Pass / fail

**Pass** when, in each pair, the PyBog loop output tracks the reference loop output:

- With CV above SP, `out_pybog_integral` equals `out_unit_integral_ref` at every reading (both step to about 5 and then rise about 5 per minute), and `out_pybog_reverse` and `out_swapped_ref` both sit at 0.
- With CV below SP, `out_pybog_reverse` equals `out_swapped_ref` at every reading (the same step and rise), and `out_pybog_integral` and `out_unit_integral_ref` both sit at 0.
- `out_pybog_limit` reads 1.0 with CV above SP and 0.0 with CV below SP.
- `LoopPoint_Pybog_Reverse` shows Loop Action **Reverse**; `LoopPoint_Pybog_Limit` shows Minimum Output 0 and Maximum Output 1.

"Equals" allows for the reading being taken by hand: the two points of a pair are read a moment apart while the outputs move about 0.08 per second.

**Fail** when the archive does not import, when a pair's outputs differ by more than that, when `out_pybog_limit` goes above 1.0, or when a property sheet shows another value. Record what was seen; each of these names a different slot that PyBog writes wrongly.

### Results

| Property | Expected | Workbench display |
|----------|----------|-------------------|
| `LoopPoint_Pybog_Reverse` Loop Action | Reverse | |
| `LoopPoint_Pybog_Limit` Minimum Output / Maximum Output | 0 / 1 | |

| `cv` | Time (s) | `out_pybog_integral` | `out_unit_integral_ref` | `out_pybog_reverse` | `out_swapped_ref` | `out_pybog_limit` |
|------|----------|----------------------|-------------------------|---------------------|-------------------|-------------------|
| 20 | 0 | | | | | |
| 20 | 30 | | | | | |
| 20 | 60 | | | | | |
| 10 | 0 | | | | | |
| 10 | 30 | | | | | |
| 10 | 60 | | | | | |

### Recorded result (earlier archive)

Owner station check on a Niagara 4.15 bench station, recorded 2026-12-07, of the archive as it was before the integral conversion was changed. It held only the first two loops, and `LoopPoint_Pybog_IC` carried `integralConstant = k / Ti = 1 / 60` for CDL `k = 1`, `Ti = 60 s`.

Property sheets: both loops SP 15, Proportional Constant 1.000, Derivative Constant 0, Bias 0, Minimum Output 0, Maximum Output 100, Execute Time 0.5 s, Loop Action Direct. Integral Constant 0.017 on `LoopPoint_Pybog_IC` and 1.000 on `LoopPoint_Unit_IC`.

Times were counted by hand and are approximate.

| `cv` | Time (s) | `out_pybog_integral` (Ki 0.017) | `out_unit_integral_ref` (Ki 1.000) |
|------|----------|---------------------------------|------------------------------------|
| 10 | steady | 0.0 | 0.0 |
| 20 | about 30 | 5.0 | 7.0 |
| 20 | about 60 | 5.1 | 9.6 |

What the readings show:

| Reading | Conclusion |
|---------|------------|
| Both outputs at 0.0 with CV below SP, rising with CV above SP | The stock Loop Action is Direct: the output rises when CV is above SP, and falls to Minimum Output when it is below. CDL `reverseActing = true` (heating, the default) is therefore Reverse, and `false` is Direct. |
| `out_pybog_integral` about 5 as soon as the error was 5 | Proportional Constant is output units per unit of error (1 x 5 = 5), with no percent-of-span scaling. |
| `out_unit_integral_ref` gained about 2.0 in 30 s and 4.6 in 60 s | Integral Constant is in repeats per minute: `Kp x error x Ki` = 5 per minute predicts +2.5 and +5.0. A per-second constant would have reached Maximum Output in about 19 s. |
| `out_pybog_integral` gained about 0.1 in 60 s | The same rule with Ki = 1/60: 5 x 0.0167 = 0.083 per minute. A CDL PID with `Ti = 60 s` integrates `k x error / Ti` = 5 per minute, so the `k / Ti` constant was 60 times too slow. |
| Both loops show Minimum Output 0 and Maximum Output 100 | These are the stock limits of a LoopPoint that has none written. |

PyBog now writes `integralConstant = 60 / Ti`. The proportional gain already multiplies the integral term in the guide's formula `KP x (ES + KI x ErrorSum)`, so `k` is not part of the integral constant. The check ran with `k = 1`, which cannot tell `60 / Ti` from `60 k / Ti`; that part rests on the guide's formula and its definition of a repeat.

---

## B. `pid_reset.bog`

**Purpose:** `resetIntegral` is an **action** slot on `LoopPoint` (linked from `reset_int.out`), matching Workbench shape: `<a n="resetIntegral" f="L"/>`.

Plant: `cv = 31.42`, `sp = 15`, `k = 1`, `integralConstant = 0.1`, integrator enabled.

### Steps

1. Import `bogs/pid_reset.bog`; enable `pid_reset_check`.
2. Let `loop_out` run **≥ 2 minutes** with `reset_int` false so integral windup is visible.
3. Pulse `reset_int` **true** for ~2 s, then false. Repeat once after another minute.
4. Hold `reset_int` **true** continuously for ~30 s (second experiment).

### Results

| Event | `loop_out` before | `loop_out` after (~5 s) | Notes |
|-------|-------------------|-------------------------|-------|
| Rising edge on `reset_int` | | | |
| While `reset_int` true | | | |
| Falling edge | | | |

### Interpretation for PyBog

| Observation | Implication |
|-------------|-------------|
| Output drops on rising edge only | Export reset as **edge-triggered** action |
| Output tracks while reset held | Model as **level** reset |
| No visible change | `resetIntegral` link or action semantics **UNVERIFIED** — check slot in module palette |

---

## C. `startup_oneshot_delay.bog`

**Purpose:** `OneShot` and `BooleanDelay` fed from `start_signal` (boolean writable **fallback true** at station start).

Delays: `onDelay` / `offDelay` = **3000 ms** each on `Start_BooleanDelay`.

### Steps

1. Import `bogs/startup_oneshot_delay.bog`.
2. **Cold start:** disable then enable the folder (or restart station). Watch **`out_one_shot`** and **`out_boolean_delay`** for **15 s**.
3. Toggle `start_signal` false → true manually; observe again.

### Results

| Scenario | `out_one_shot` at start | `out_boolean_delay` at start | After manual `start_signal` ↑ |
|----------|-------------------------|------------------------------|-------------------------------|
| Folder enable / restart | | | |

### Interpretation for PyBog

| Observation | Implication |
|-------------|-------------|
| OneShot pulses once at startup | CDL edge blocks need **startup** edge when driven from const/fallback |
| BooleanDelay begins timing at startup while `in` true | `TrueDelay` lowering must account for **initial true** |
| Delay waits for false→true | Standard delay semantics |

---

## D. `sample_trigger.bog`

**Purpose:** Timing of **periodic pulses** (`period = 10 s`, `shift = 0`).

**Important:** PyBog’s CDL installer calls `add_cdl_sample_trigger` → **`cdlSim:SampleTrigger`**, which cannot be deployed. This bog uses a **stock** chain with the same period:

- `Sample_Period_10s` (`kitControl:MultiVibrator`, period **10000 ms**)
- `Sample_Pulse` (`kitControl:OneShot` on vibrator edges)
- `Pulse_Counter` (`countUp` on each pulse)

Watch **`pulse_count`** and **`last_pulse`**.

### Steps

1. Import `bogs/sample_trigger.bog`; enable folder.
2. Record **wall time of first** `last_pulse` true after enable.
3. Record times of the **next three** pulses (or use `pulse_count` increments).

### Results

| Pulse # | Time since folder enable (s) |
|---------|-------------------------------|
| 1 | |
| 2 | |
| 3 | |
| 4 | |

Average spacing: _____ s

### Interpretation for PyBog

| Observation | Implication |
|-------------|-------------|
| Spacing ≈ 10 s | Confirms period timing basis for stock timer choice |
| First pulse at t=0 vs t=10 | Sets `shift`/phase for a future stock `SampleTrigger` mapping |
| Differs from offline `cdlSim` | Keep station note on **sim vs wire-sheet** divergence |

---

## E. `leadlag_reltime.bog`

**Purpose:** How Workbench displays **`maxRuntime = 90000`** ms on `kitControl:LeadLagRuntime` (`LeadLag_RelTime_Probe`).

### Steps

1. Import `bogs/leadlag_reltime.bog`.
2. Open `LeadLag_RelTime_Probe` properties; record displayed **maxRuntime** (units and numeric value).
3. Optionally toggle `enable_in` and observe `leadlag_out_a`.

### Results

| Property slot | Raw XML (`v=`) | Workbench display |
|---------------|----------------|-------------------|
| `maxRuntime` | 90000 | |

### Interpretation for PyBog

| Observation | Implication |
|-------------|-------------|
| Shows **90 s** | RelTime ms → display seconds (÷1000) for this slot |
| Shows **90000 s** | Display is **ms**; do not double-convert in exporter |
| Other | Document slot-specific RelTime formatting |

---

## F. `latch_pulse.bog`

**Purpose:** `OneShot` pulse width and `BooleanLatch` vs CDL **Latch** (clear wins; no set after clear without new `u` rise).

Layout:

- `set_u` → `set_pulse` (`time` = **3000 ms**) → `Latch.clock`
- `set_u` ∧ ¬`clear_in` → `Latch.in`
- Monitor **`out_latch`**, **`out_one_shot`**

### Steps

1. Import `bogs/latch_pulse.bog`.
2. Pulse `set_u` true ~1 s; note **`out_one_shot`** width and **`out_latch`**.
3. While `out_one_shot` still true, pulse **`clear_in`** true ~1 s.
4. Drop `clear_in`, then raise `set_u` again without a gap; record whether latch sets.

### Results

| Step | `out_one_shot` | `out_latch` |
|------|----------------|-------------|
| `set_u` pulse | | |
| `clear_in` during pulse | | |
| `set_u` again after clear | | |

### Interpretation for PyBog

| Observation | Implication |
|-------------|-------------|
| Clear forces false while high | Match CDL `clr` priority in lowering |
| Set ignored until new rising edge on `set_u` | BooleanLatch **clock** matches CDL `u` edge semantics |
| Latch holds through clear | **UNVERIFIED** — revise `Logical.Latch` wiring in exporter |

---

## G. `boolean_select.bog`

**Purpose:** Confirm **`select`** indexing: NumericSelect uses **1 → inA**; verify **BooleanSelect** uses the same rule.

Defaults: `Input_A=false`, `Input_B=true`, `Input_C=false`. Toggle **`select_value`** among **1**, **2**, **3**; read **`selected_out`**.

**Note:** `select_value` is a `NumericWritable`; PyBog links it through **`conv:StatusNumericToStatusEnum`** into `Bool_Select.select` (declared **StatusEnum**, matching `NumericSelect`).

### Steps

1. Import `bogs/boolean_select.bog`.
2. Set `select_value` to 1, 2, 3 in turn (wait ~2 s each).
3. Record `selected_out` for each.

### Results

| `select_value` | `selected_out` | Expected if 1=inA |
|----------------|----------------|---------------------|
| 1 | false (PASS 2026-12-12) | false (A) |
| 2 | true (PASS 2026-12-12) | true (B) |
| 3 | false (PASS 2026-12-12) | false (C) |

### Interpretation for PyBog

| Observation | Implication |
|-------------|-------------|
| 1 = inA | Same indexing as `NumericSelect`; document for bool export |
| 0-based or inverted | Adjust `BooleanSelect` mapping |
| Converter required on `select` | Add explicit conversion in builder |

---

## UNVERIFIED slot summary

| Component / slot | Status |
|------------------|--------|
| `BooleanSelect` / `inA`–`inC` letter order | Station-checked 2026-12-12 (`wb-punchlist-w-booleanselect`): select 1→inA, 2→inB, 3→inC |
| `BooleanSelect` / `select` enum ordinals | Station-checked 2026-12-12 with NumericWritable → StatusNumericToStatusEnum |
| `LoopPoint` / `loopAction = reverse` | Station-checked 2026-12-12 (section A / wb-punchlist-w-pid): Reverse floored with CV above SP |
| `LoopPoint` / `minimumOutput`, `maximumOutput` | Station-checked 2026-12-12: limited loop held at 1.0 |
| `LoopPoint` / `derivativeConstant` | Not exercised in these bogs; PyBog does not write it for a CDL PID |
| `cdlSim:SampleTrigger` | No stock wire-sheet equivalent in PyBog yet |