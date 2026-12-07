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

**Still unverified on station:** PID scaling units, `resetIntegral` behavior, oneshot delay timing, `LeadLag` relative-time units, latch/select behavior, and the empty results tables below.

**Validation ladder (builder → pack pytest → BogCheck → optional live station check):** [docs/station-parse-check.md](../../docs/station-parse-check.md). After you fill the tables below, record whether a live parse check was run and pass/fail/unavailable.

**Why handles matter when importing multiple files:** [Lessons from the first station import](../../docs/headless-validation.md#lessons-from-the-first-station-import) (`docs/headless-validation.md`).

**PyBog mapping notes (no station names):**

| Topic | PyBog CDL lowering today |
|--------|---------------------------|
| PID `k`, `Ti` | `proportionalConstant = k`, `integralConstant = k / Ti` (see `install_pid_loop` in `compose.py`; not edited in this pack) |
| `SampleTrigger` | `add_cdl_sample_trigger` → `cdlSim:SampleTrigger` (**not** importable; `BogFolderBuilder.save()` refuses `cdlSim`) |
| `Logical.Latch` | Maps to `kitControl:BooleanLatch` (clock / `in` wiring differs from CDL; see mapping note in repo) |
| `BooleanSelect` | `inA`–`inC` are **StatusBoolean**; `select` is **StatusEnum** (same as `NumericSelect`). Index → letter order **UNVERIFIED** on station. |
| `LeadLagRuntime` outputs | `outA` used in `examples/lead_lag_runtime_block_playground.py` golden XML; if your module build differs, read output slot names on the block (**UNVERIFIED** on station). |

---

## A. `pid_scaling.bog`

**Purpose:** Back out **integral time units** (per-second vs repeats-per-minute), **output range** (0..1 vs 0..100), and default **min/max** on `LoopPoint.out`.

**Fixed plant:** `sp = 15`, `cv = 10` (error = 5). `loopEnable` true. `k = 1`.

| Block | `proportionalConstant` | `integralConstant` |
|--------|------------------------|----------------------|
| `LoopPoint_Pybog_IC` | 1.0 | `1/60` ≈ 0.016667 (PyBog CDL for `k=1`, `Ti=60 s`) |
| `LoopPoint_Unit_IC` | 1.0 | `1.0` (reference gain for unit comparison) |

### Steps

1. Import `bogs/pid_scaling.bog`; enable the `pid_scaling_check` folder.
2. Confirm `sp` and `cv` read 15 and 10 (adjust if needed).
3. Do **not** toggle inputs during the run.
4. Record **`out_pybog_integral`** and **`out_unit_integral_ref`** at **t = 0 s**, **60 s**, and **120 s** after enable (wall clock or Workbench time).

### Results

| Time (s) | `out_pybog_integral` | `out_unit_integral_ref` |
|---------|----------------------|-------------------------|
| 0 | | |
| 60 | | |
| 120 | | |

**Workbench display:** note min/max/facets on both `LoopPoint` outputs if visible.

### Interpretation for PyBog

| Observation | Implication for lowering |
|-------------|---------------------------|
| `out_pybog_integral` rises ~5×60×(1/60) over 60 s (i.e. ~5 in the same units as error) | Integral uses **error × time** with `integralConstant = k/Ti` in **per-second** form |
| Rise over 60 s matches `5 × 1.0` on the unit block | `integralConstant` acts as **repeats per minute** style gain, not `k/Ti` |
| Output clamps at 0 and 1 (or 0 and 100) | Document export clamp semantics for commissioning |
| Outputs differ only by scale factor | Confirm proportional path; fix only integral unit conversion |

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
| 1 | | false (A) |
| 2 | | true (B) |
| 3 | | false (C) |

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
| `BooleanSelect` / `inA`–`inC` letter order | Assumed same as `NumericSelect`; confirm on station |
| `BooleanSelect` / `select` enum ordinals | Auto-converted from `select_value`; confirm display ordinals match index 1 = inA |
| `LoopPoint` / min, max, output limits | Not exercised in these bogs |
| `cdlSim:SampleTrigger` | No stock wire-sheet equivalent in PyBog yet |