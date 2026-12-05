# CDL Coverage and Parity

This document tracks how **ASHRAE 231 / OpenBuildingControl (CDL)** elementary blocks map to Niagara `kitControl` components in PyBog, and reports offline parity results from the bundled reference traces.

## Mapping summary

Run `python -c "from bog_builder.cdl.mapping import coverage_summary; print(coverage_summary())"` for current counts.

Authoritative definitions: `bog_builder.cdl.mapping.CDL_KITCONTROL_MAPPINGS`.

## Mapping table

| CDL class | kitControl target | Status | Notes |
|-----------|-------------------|--------|-------|
| `CDL.Reals.Add` | `kitControl:Add` | exact | |
| `CDL.Reals.Subtract` | `kitControl:Subtract` | exact | |
| `CDL.Reals.Product` | `kitControl:Multiply` | exact | |
| `CDL.Reals.Division` | `kitControl:Divide` | exact | |
| `CDL.Reals.Abs` | `kitControl:AbsValue` | exact | |
| `CDL.Reals.Max` | `kitControl:Maximum` | exact | |
| `CDL.Reals.Min` | `kitControl:Minimum` | exact | |
| `CDL.Reals.Modulo` | `kitControl:Modulus` | exact | |
| `CDL.Reals.Gain` | `kitControl:Multiply` | approximate | `NumericConst` scale + Multiply |
| `CDL.Reals.Less` | `kitControl:LessThan` | exact | |
| `CDL.Reals.LessEqual` | `kitControl:LessThanEqual` | exact | |
| `CDL.Reals.Greater` | `kitControl:GreaterThan` | exact | |
| `CDL.Reals.GreaterEqual` | `kitControl:GreaterThanEqual` | exact | |
| `CDL.Reals.Equal` | `kitControl:Equal` | exact | |
| `CDL.Reals.NotEqual` | `kitControl:NotEqual` | exact | |
| `CDL.Reals.Sources.Constant` | `kitControl:NumericConst` | exact | |
| `CDL.Reals.Line` | `kitControl:Reset` | approximate | CDL `x1/f1/x2/f2` → Reset limits |
| `CDL.Reals.Limiter` | `Maximum` + `Minimum` | approximate | Composed in `cdl.compose` |
| `CDL.Reals.Switch` | `kitControl:NumericSwitch` | approximate | |
| `CDL.Reals.PID` | `kitControl:LoopPoint` | approximate | Anti-windup / sampling differ |
| `CDL.Reals.PIDWithReset` | `kitControl:LoopPoint` | approximate | Reset tracking not identical |
| `CDL.Reals.G36.TrimAndRespond` | — | unsupported | No kitControl equivalent |
| `CDL.Reals.Hysteresis` | — | unsupported | Compose manually |
| `CDL.Integers.Add` | `kitControl:Add` | approximate | Numeric wiresheet semantics |
| `CDL.Integers.Sources.Constant` | `kitControl:NumericConst` | approximate | |
| `CDL.Logical.And` | `kitControl:And` | exact | |
| `CDL.Logical.Or` | `kitControl:Or` | exact | |
| `CDL.Logical.Xor` | `kitControl:Xor` | exact | |
| `CDL.Logical.Not` | `kitControl:Not` | exact | |
| `CDL.Logical.Sources.Constant` | `kitControl:BooleanConst` | exact | |
| `CDL.Logical.Switch` | `kitControl:BooleanSwitch` | exact | |
| `CDL.Logical.Latch` | `kitControl:BooleanLatch` | approximate | Clock semantics differ |
| `CDL.Logical.Pre` | `kitControl:BooleanDelay` | approximate | Fall timing differs |
| `CDL.Logical.Timer` | `kitControl:BooleanDelay` | approximate | Sample/hold semantics differ |
| `CDL.Conversions.BooleanToReal` | — | approximate | Needs converter blocks |
| `CDL.Conversions.RealToBoolean` | — | approximate | Usually built from compares |
| `CDL.Discrete.UnitDelay` | `kitControl:NumericDelay` | approximate | Wire `updateTime` explicitly |
| `CDL.Discrete.ZeroOrderHold` | `kitControl:NumericDelay` | approximate | |

## CDL-JSON importer

`bog_builder.cdl.import_cdl_json` accepts a CDL-JSON sequence document (blocks, connections, interface points) and builds a `BogFolderBuilder` graph. **Exact** mappings import directly; **approximate** mappings (including composite Gain, Limiter, and Line) import when `allow_approximate=True` (default). **Unsupported** classes fail at import with a clear error.

Example wire sheets: [examples/cdl_bogs/](../examples/cdl_bogs/README.md).

## Offline simulator

`bog_builder.cdl.SimulationGraph` steps supported `kitControl` blocks in Python so generated wire sheets can be replayed without Niagara Workbench.

## Parity harness

`tests/cdl/test_parity.py` replays bundled reference traces (CDL-style step vectors, fixed tolerances — never loosened to pass).

### Current results (bundled traces)

| Trace | Signals checked | Pass rate |
|-------|-----------------|-----------|
| `CDL.Reals.Add` | 2 / 2 | 100% |
| `CDL.Reals.Greater` | 4 / 4 | 100% |
| `CDL.Logical.And` | 3 / 3 | 100% |
| **Overall** | **9 / 9** | **100%** |

Reproduce:

```bash
pytest tests/cdl/test_parity.py -q
```

### LBNL / modelica-json traces

Reference traces follow the *style* of Modelica Buildings Library CDL validation cases (step tables with declared tolerances). CDL-JSON sources for example bogs are vendored under `examples/cdl_bogs/sources/` with attribution in that folder’s README.