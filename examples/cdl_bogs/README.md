# CDL-generated kitControl wire sheets

`.bog` files are compiled from [CDL-JSON](sources/README.md) via `bog_builder.cdl.import_cdl_json`. Layout is left-to-right (inputs → logic → outputs) from `BogFolderBuilder`.

Regenerate fixtures and bogs:

```bash
python examples/cdl_bogs/generate_elementary_sources.py   # writes sources/elementary/ and sources/importer_fixtures/
python examples/cdl_bogs/build_cdl_bogs.py                # runs generator, then imports every sources/**/*.json
```

For Modelica CDL through to a `.bog`, see [`making_cdl/`](making_cdl/README.md) and [docs/ai-agent-workflow.md](../../docs/ai-agent-workflow.md).

Every generated bog carries a developer note on the wire sheet (`b:WsTextBlock` named `DevNote`, below the blocks on the same grid). It says what the sequence does (from the CDL class documentation of the Modelica Buildings Library v14.0.0 where available), how its blocks map to kitControl, its inputs and outputs, and how faithful the export is: any stock stand-in is listed under an `APPROXIMATION` heading. The cross-engine verdict and the source sha256 are appended. Pass `dev_note=False` to `import_cdl_json` to omit it.

Each import prints its blocking findings and non-stock notes (`--quiet`: blocking only; stock diagnostics are not printed). `--diagnostics-json FILE` records every finding, blocking or not, for written and rejected sequences.

`--policy commissioning` refuses any sequence with a blocking finding, removes that sequence's archive from an earlier run, and exits non-zero. It refuses known differences only: non-blocking notes (for example the default `TriggeredSampler` initialization rule) still apply, and accepted archives have not been validated on a station. See [Build & verification](https://bbartling.github.io/pybog/build-verification.html) on the documentation site.

## Elementary library (`elementary/`)

| Bog | CDL focus |
|-----|-----------|
| `elementary/reals_add.bog` | `Reals.Add` |
| `elementary/reals_subtract.bog` | `Reals.Subtract` |
| `elementary/reals_multiply.bog` | `Reals.Product` |
| `elementary/reals_divide.bog` | `Reals.Division` |
| `elementary/reals_gain.bog` | `Reals.Gain` (composite) |
| `elementary/reals_abs.bog` | `Reals.Abs` |
| `elementary/reals_max.bog` / `reals_min.bog` | `Reals.Max` / `Min` |
| `elementary/reals_modulo.bog` | `Reals.Modulo` |
| `elementary/reals_average.bog` | `Reals.Average` |
| `elementary/reals_equal.bog` | `Reals.Equal` |
| `elementary/reals_greater.bog` | `Reals.Greater` + constant |
| `elementary/reals_limiter.bog` | `Reals.Limiter` (composite) |
| `elementary/reals_line.bog` | `Reals.Line` → `Reset` |
| `elementary/reals_switch.bog` | `Reals.Switch` |
| `elementary/reals_hysteresis.bog` | `Reals.Hysteresis` (composite) |
| `elementary/reals_limit_slew_rate.bog` | `Reals.LimitSlewRate` |
| `elementary/reals_pid.bog` | `Reals.PID` |
| `elementary/reals_lim_pid.bog` | `Reals.LimPID` (composite) |
| `elementary/logical_and.bog` | `Logical.And` |
| `elementary/logical_or.bog` / `xor.bog` / `not.bog` | `Or` / `Xor` / `Not` |
| `elementary/logical_switch.bog` | `Logical.Switch` |
| `elementary/logical_latch.bog` | `Logical.Latch` |
| `elementary/logical_timer.bog` | `Logical.Timer` |
| `elementary/logical_edge.bog` | `Logical.Edge` |
| `elementary/logical_nand.bog` | `Logical.Nand` (composite) |
| `elementary/conversion_boolean_to_real.bog` | `Conversions.BooleanToReal` |
| `elementary/conversion_real_to_boolean.bog` | `Conversions.RealToBoolean` |
| `elementary/discrete_unit_delay.bog` | `Discrete.UnitDelay` |
| `elementary/discrete_zero_order_hold.bog` | `Discrete.ZeroOrderHold` |
| `elementary/integers_add.bog` | `Integers.Add` |

## Official Guideline 36 sequences (`official/`)

One archive per G36 block class of the Modelica Buildings Library v14.0.0 that imports today; pass counts and blockers are in [docs/g36-official-sweep.md](../../docs/g36-official-sweep.md). Sequences that do not import yet are reported and skipped.

## Importer fixtures (`importer_fixtures/`)

Small hand-written HVAC sequences that exercise the importer. They are not the official Guideline 36 sequences.

| Bog | Description | Gaps |
|-----|-------------|------|
| `importer_fixtures/duct_static_oat_reset.bog` | OAT → duct static line reset only | No trim and respond |
| `importer_fixtures/economizer_free_cool.bog` | OAT vs RAT − Δ | No enthalpy / damper modulation |
| `importer_fixtures/economizer_high_limit.bog` | OAT high limit interlock | — |
| `importer_fixtures/min_outdoor_air_enable.bog` | Min OA when fan + schedule | No airflow trim |
| `importer_fixtures/vav_damper_min_flow.bog` | Cooling + minimum damper | — |
| `importer_fixtures/vav_cooling_only.bog` | Zone cooling call | — |
| `importer_fixtures/vav_reheat_terminal.bog` | Reheat when cold and not cooling | — |
| `importer_fixtures/single_zone_vav.bog` | Occ-based SP + PI-ish damper | Approximate gain/limit only |
| `importer_fixtures/plant_enable.bog` | Plant enable interlocks | — |
| `importer_fixtures/chiller_staging.bog` | Load ÷ capacity clamped to 1–4: fractional capacity demand in chiller-equivalents (250 t / 200 t = 1.25), not a stage count | No ceiling, lead/lag, or stage-up/stage-down policy |
| `importer_fixtures/boiler_staging.bog` | Heating load staging | Same |

Mapping table and counts: [docs/kitcontrol/index.md](../../docs/kitcontrol/index.md).