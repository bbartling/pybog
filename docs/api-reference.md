# `BogFolderBuilder` API reference

High-level wrappers around Niagara `kitControl` and control palette types. Prefer these over raw `add_component` (the low-level entry point is intentionally restricted).

## 1. Writable points (wiresheet I/O)

### `add_numeric_writable`

Creates `control:NumericWritable`.

```python
def add_numeric_writable(
    self,
    name: str,
    default_value: float = 0.0,
    precision: int = 2,
    units: str = "u:null",
) -> None:
```

### `add_boolean_writable`

Creates `control:BooleanWritable`.

```python
def add_boolean_writable(
    self,
    name: str,
    default_value: bool = False,
) -> None:
```

### `add_enum_writable`

Creates `control:EnumWritable`.

```python
def add_enum_writable(
    self,
    name: str,
    facets: str,
    default_value: str = "0",
) -> None:
```

- **`facets`** — Niagara enumeration string (e.g. `"range=E:{Off=0,On=1}"`).
- **`default_value`** — ordinal index as string (e.g. `"0"`).

## 2. Enumeration helpers

### `define_enum_range`

```python
def define_enum_range(
    self,
    name: str,
    mapping: Dict[str, int],
) -> None:
```

Register a reusable tag → ordinal map (e.g. `{"Occupied": 0, "Unoccupied": 1}`).

### `add_enum_writable_by_name` / `add_enum_const_by_name`

Create `EnumWritable` or `EnumConst` using a range registered with `define_enum_range`.

## 3. Constants

| Method | Niagara type |
| --- | --- |
| `add_numeric_const(name, value)` | `kitControl:NumericConst` |
| `add_boolean_const(name, value)` | `kitControl:BooleanConst` |
| `add_enum_const(name, facets, value)` | `kitControl:EnumConst` |

## 4. Math

| Method | Niagara type |
| --- | --- |
| `add_add(name)` | `kitControl:Add` |
| `add_subtract(name)` | `kitControl:Subtract` |
| `add_multiply(name)` | `kitControl:Multiply` |
| `add_divide(name)` | `kitControl:Divide` |
| `add_average(name)` | `kitControl:Average` |
| `add_minimum(name)` | `kitControl:Minimum` |
| `add_maximum(name)` | `kitControl:Maximum` |
| `add_reset(name)` | `kitControl:Reset` |
| `add_abs_value(name)` | `kitControl:AbsValue` |
| `add_modulus(name)` | `kitControl:Modulus` |
| `add_power(name)` | `kitControl:Power` |
| `add_sine_wave(name)` | `kitControl:SineWave` |

## 5. Logic and comparison

| Method | Niagara type |
| --- | --- |
| `add_and(name)` | `kitControl:And` |
| `add_or(name)` | `kitControl:Or` |
| `add_xor(name)` | `kitControl:Xor` |
| `add_not(name)` | `kitControl:Not` |
| `add_equal(name)` | `kitControl:Equal` |
| `add_not_equal(name)` | `kitControl:NotEqual` |
| `add_greater_than(name)` | `kitControl:GreaterThan` |
| `add_greater_than_equal(name)` | `kitControl:GreaterThanEqual` |
| `add_less_than(name)` | `kitControl:LessThan` |
| `add_less_than_equal(name)` | `kitControl:LessThanEqual` |

## 6. Timers and delays

Time arguments accept milliseconds (`int`) or strings like `"30s"` / `"5m"`.

### `add_boolean_delay`

```python
def add_boolean_delay(
    self,
    name: str,
    on_delay: str | int | None = None,
    off_delay: str | int | None = None,
    properties: dict | None = None,
) -> None:
```

### `add_numeric_delay`

```python
def add_numeric_delay(
    self,
    name: str,
    update_time: str | int | None = None,
    max_step_size: float | None = None,
    properties: dict | None = None,
) -> None:
```

| Method | Niagara type |
| --- | --- |
| `add_multi_vibrator(name, period_ms)` | `kitControl:MultiVibrator` |
| `add_one_shot(name)` | `kitControl:OneShot` |

## 7. HVAC and sequencing

| Method | Niagara type |
| --- | --- |
| `add_lead_lag_cycles(name)` | `kitControl:LeadLagCycles` |
| `add_lead_lag_runtime(name)` | `kitControl:LeadLagRuntime` |
| `add_loop_point(name)` | `kitControl:LoopPoint` |
| `add_tstat(name)` | `kitControl:Tstat` |

## 8. Latch and switch

| Method | Niagara type |
| --- | --- |
| `add_boolean_latch(name)` | `kitControl:BooleanLatch` |
| `add_numeric_latch(name)` | `kitControl:NumericLatch` |
| `add_boolean_switch(name)` | `kitControl:BooleanSwitch` |
| `add_numeric_switch(name)` | `kitControl:NumericSwitch` |

## 9. Utility

### `add_counter`

```python
def add_counter(
    self,
    name: str,
    count_increment: float = 1.0,
    precision: int | None = None,
    properties: dict | None = None,
) -> None:
```

### `add_numeric_select`

Selects one numeric input by index (`kitControl:NumericSelect`).

## 10. Schedules

| Method | Niagara type |
| --- | --- |
| `add_boolean_schedule(name, properties)` | `sch:BooleanSchedule` |
| `add_numeric_schedule(name, properties)` | `sch:NumericSchedule` |
| `add_enum_schedule(name, properties)` | `sch:EnumSchedule` |

## Linking and I/O

- `add_link(source_name, source_slot, target_name, target_slot)` — validates types and inserts converters when needed. The four names go through `LinkDefinition` first (non-empty, surrounding whitespace removed, a slot cannot link to itself), so the model and the builder cannot disagree.
- `start_sub_folder(name)` / `end_sub_folder()` — optional folder hierarchy.
- `save(file_path)` — write a `.bog` zip archive.
- Properties — the typed methods for the points, constants, switches, delays, `Counter`, `Reset`, `LoopPoint`, `Psychrometric` and the schedules write a fixed set of properties. `add_loop_point` raises `ValueError` for a key outside `loopEnable`, `controlledVariable`, `setpoint`, `loopAction`, `proportionalConstant`, `integralConstant`, `derivativeConstant`, `minimumOutput`, `maximumOutput`; the other fixed types log a warning that names the key. Nothing is left out of an archive without a message.
- Messages — the builder prints nothing. Warnings go to the `bog_builder.builder` logger; `BogFolderBuilder(name, debug=True)` also logs its layout decisions and the converters it applies there at `DEBUG` level (`logging.basicConfig(level=logging.DEBUG)` shows them).

See [builder-tutorial.md](builder-tutorial.md) and [architecture.md](architecture.md).