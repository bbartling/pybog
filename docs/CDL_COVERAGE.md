# CDL Coverage and Parity

This document tracks how **ASHRAE 231 / OpenBuildingControl (CDL)** elementary blocks map to Niagara `kitControl` components in PyBog, and reports offline parity results from the bundled reference traces.

## Mapping table

| CDL class | kitControl target | Status | Notes |
|-----------|-------------------|--------|-------|
| `CDL.Reals.Add` | `kitControl:Add` | exact | |
| `CDL.Reals.Subtract` | `kitControl:Subtract` | exact | |
| `CDL.Reals.Product` | `kitControl:Multiply` | exact | |
| `CDL.Reals.Division` | `kitControl:Divide` | exact | |
| `CDL.Reals.Gain` | `kitControl:Multiply` | approximate | Implemented with a `NumericConst` scale factor |
| `CDL.Reals.Less` | `kitControl:LessThan` | exact | |
| `CDL.Reals.LessEqual` | `kitControl:LessThanEqual` | exact | |
| `CDL.Reals.Greater` | `kitControl:GreaterThan` | exact | |
| `CDL.Reals.GreaterEqual` | `kitControl:GreaterThanEqual` | exact | |
| `CDL.Reals.Equal` | `kitControl:Equal` | exact | |
| `CDL.Reals.NotEqual` | `kitControl:NotEqual` | exact | |
| `CDL.Reals.Sources.Constant` | `kitControl:NumericConst` | exact | |
| `CDL.Reals.PID` | `kitControl:LoopPoint` | approximate | Anti-windup / sampling differ |
| `CDL.Reals.PIDWithReset` | `kitControl:LoopPoint` | approximate | Reset tracking not identical |
| `CDL.Reals.G36.TrimAndRespond` | — | unsupported | No kitControl equivalent |
| `CDL.Integers.Add` | `kitControl:Add` | approximate | Numeric wiresheet semantics |
| `CDL.Integers.Sources.Constant` | `kitControl:NumericConst` | approximate | |
| `CDL.Logical.And` | `kitControl:And` | exact | |
| `CDL.Logical.Or` | `kitControl:Or` | exact | |
| `CDL.Logical.Xor` | `kitControl:Xor` | exact | |
| `CDL.Logical.Not` | `kitControl:Not` | exact | |
| `CDL.Logical.Sources.Constant` | `kitControl:BooleanConst` | exact | |
| `CDL.Logical.Pre` | `kitControl:BooleanDelay` | approximate | Fall timing differs |
| `CDL.Logical.Timer` | `kitControl:BooleanDelay` | approximate | Sample/hold semantics differ |
| `CDL.Conversions.BooleanToReal` | — | approximate | Needs converter blocks |
| `CDL.Conversions.RealToBoolean` | — | approximate | Usually built from compares |

Authoritative definitions live in `bog_builder.cdl.mapping.CDL_KITCONTROL_MAPPINGS`.

## CDL-JSON importer

`bog_builder.cdl.import_cdl_json` accepts a **minimal** CDL-JSON sequence document (blocks, exact-class connections, interface points) and builds a `BogFolderBuilder` graph. Only **exact** mappings are supported by the importer today.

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

Reference traces are aligned with the *style* of Modelica Buildings Library CDL validation cases (step tables with declared tolerances). Additional cases from the public `modelica-json` `test/FromModelica` corpus will be vendored into `tests/cdl/fixtures/` as the importer gains composite-block support.