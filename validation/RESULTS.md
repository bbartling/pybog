# CDL cross-engine parity

_Generated pins.json pinned toolchains (full cross-engine run). Pinned dependencies: `pins.json`._

| Case | PyBog | Open Control Engine | obc (NF CDL compiler JS) |
| --- | --- | --- | --- |
| `step.reals.add` — CDL.Reals.Add | pass; max_err=0; 2/2 | pass; max_err=0; 2/2 | skip; step fixtures use explicit expected tables; obc compared on lbnl_reference cases |
| `step.reals.greater` — CDL.Reals.Greater | pass; max_err=0; 4/4 | pass; max_err=0; 4/4 | skip; step fixtures use explicit expected tables; obc compared on lbnl_reference cases |
| `step.logical.and` — CDL.Logical.And | pass; max_err=0; 3/3 | pass; max_err=0; 3/3 | skip; step fixtures use explicit expected tables; obc compared on lbnl_reference cases |
| `lbnl.reals.add` — CDL.Reals.Validation.Add | pass; max_err=0; 101/101 | pass | pass; max_err=0; 101/101 |
| `lbnl.reals.greater` — CDL.Reals.Validation.Greater | pass; max_err=0; 202/202 | pass | pass; max_err=0; 202/202 |
| `lbnl.logical.and` — CDL.Logical.Validation.And | pass; max_err=0; 101/101 | fail; verify failures_total=3 (98/101 passed) | pass; max_err=0; 101/101 |
| `lbnl.reals.multisum` — CDL.Reals.Validation.MultiSum | pass; max_err=0; 303/303 | pass | pass; max_err=0; 303/303 |
| `lbnl.logical.xor` — CDL.Logical.Validation.Xor | pass; max_err=0; 101/101 | fail; verify failures_total=8 (93/101 passed) | pass; max_err=0; 101/101 |
| `lbnl.reals.modulo` — CDL.Reals.Validation.Modulo | pass; max_err=0; 101/101 | pass | pass; max_err=0; 101/101 |
| `lbnl.reals.limit_slew` — CDL.Reals.Validation.LimitSlewRate | pass; max_err=0; 101/101 | pass | pass; max_err=0; 101/101 |
| `lbnl.reals.integrator_reset` — CDL.Reals.Validation.IntegratorWithReset | fail; max_err=1.15; 100/101; intWitRes1.y @ t=0.2 ref=-1 model=-2.15 | fail; verify failures_total=9 (92/101 passed) | fail; max_err=1.15; 100/101; match ratio 0.9901 |
| `lbnl.reals.sources.ramp` — CDL.Reals.Sources.Validation.Ramp | pass; max_err=0; 101/101 | pass | pass; max_err=0; 101/101 |
| `lbnl.logical.multi_and` — CDL.Logical.Validation.MultiAnd | pass; max_err=0; 101/101 | fail; verify failures_total=10 (91/101 passed) | pass; max_err=0; 101/101 |
| `lbnl.psychrometrics.wetbulb` — CDL.Psychrometrics.Validation.WetBulb | pass; max_err=0; 202/202 | pass | pass; max_err=0; 202/202 |
| `lbnl.psychrometrics.dewpoint` — CDL.Psychrometrics.Validation.DewPoint | pass; max_err=0; 202/202 | pass | pass; max_err=0; 202/202 |
| `lbnl.psychrometrics.enthalpy` — CDL.Psychrometrics.Validation.SpecificEnthalpy | pass; max_err=0; 101/101 | pass | pass; max_err=0; 101/101 |
| `lbnl.g36.time_suppression_pos` — G36 Generic.Validation.TimeSuppressionPositiveStartTime | pass; max_err=0; 202/202 | pass | pass; max_err=0; 202/202 |
| `lbnl.g36.time_suppression_neg` — G36 Generic.Validation.TimeSuppressionNegativeStartTime | pass; max_err=0; 202/202 | pass | pass; max_err=0; 202/202 |
| `lbnl.logical.multi_or` — CDL.Logical.Validation.MultiOr | pass; max_err=0; 303/303 | fail; verify failures_total=32 (271/303 passed) | pass; max_err=0; 303/303 |
| `lbnl.reals.sin` — CDL.Reals.Validation.Sin | pass; max_err=0; 101/101 | pass | pass; max_err=0; 101/101 |
| `lbnl.reals.cos` — CDL.Reals.Validation.Cos | pass; max_err=0; 101/101 | pass | pass; max_err=0; 101/101 |
| `lbnl.reals.tan` — CDL.Reals.Validation.Tan | pass; max_err=0; 101/101 | pass | pass; max_err=0; 101/101 |
| `lbnl.reals.asin` — CDL.Reals.Validation.Asin | pass; max_err=0; 101/101 | pass | pass; max_err=0; 101/101 |
| `lbnl.reals.acos` — CDL.Reals.Validation.Acos | pass; max_err=0; 101/101 | pass | pass; max_err=0; 101/101 |
| `lbnl.reals.atan` — CDL.Reals.Validation.Atan | pass; max_err=0; 101/101 | pass | pass; max_err=0; 101/101 |
| `lbnl.reals.atan2` — CDL.Reals.Validation.Atan2 | pass; max_err=0; 101/101 | pass | pass; max_err=0; 101/101 |
| `lbnl.reals.exp` — CDL.Reals.Validation.Exp | pass; max_err=0; 101/101 | pass | pass; max_err=0; 101/101 |
| `lbnl.reals.log` — CDL.Reals.Validation.Log | pass; max_err=0; 101/101 | pass | pass; max_err=0; 101/101 |
| `lbnl.reals.log10` — CDL.Reals.Validation.Log10 | pass; max_err=0; 101/101 | pass | pass; max_err=0; 101/101 |
| `lbnl.reals.sqrt` — CDL.Reals.Validation.Sqrt | pass; max_err=0; 101/101 | pass | pass; max_err=0; 101/101 |
| `lbnl.reals.derivative` — CDL.Reals.Validation.Derivative | fail; max_err=0.0379338; 197/202; der2.y @ t=0.1 ref=1.26157 model=1.29951 | fail; verify failures_total=1454 (548/2002 passed) | fail; max_err=0.0379338; 197/202; match ratio 0.9752 |
| `g36.import.boiler_staging` — G36 boiler_staging CDL import | pass; max_err=0; 8/8 | pass; max_err=0; 8/8 | pass; max_err=0; 8/8 |
| `g36.import.chiller_staging` — G36 chiller_staging CDL import | pass; max_err=0; 8/8 | pass; max_err=0; 8/8 | pass; max_err=0; 8/8 |
| `g36.import.duct_static_oat_reset` — G36 duct_static_oat_reset CDL import | pass; max_err=0; 10/10 | pass; max_err=0; 10/10 | pass; max_err=0; 10/10 |
| `g36.import.economizer_free_cool` — G36 economizer_free_cool CDL import | pass; max_err=0; 8/8 | pass; max_err=0; 8/8 | pass; max_err=0; 8/8 |
| `g36.import.economizer_high_limit` — G36 economizer_high_limit CDL import | pass; max_err=0; 8/8 | pass; max_err=0; 8/8 | pass; max_err=0; 8/8 |
| `g36.import.g36_duct_static_trim_respond` — G36 duct static trim/respond CDL import | pass; max_err=0; 5/5; no peer engine to compare; traces produced | unsupported; Unofficial Buildings.Controls.OBC.CDL.Reals.G36.TrimAndRespond is not in the OCE catalog or official CDL; official TrimAndRespond lives under Buildings.Controls.OBC.ASHRAE.G36.Generic with different parameters and ports. | unsupported; Unofficial Buildings.Controls.OBC.CDL.Reals.G36.TrimAndRespond is not in the OCE catalog or official CDL; official TrimAndRespond lives under Buildings.Controls.OBC.ASHRAE.G36.Generic with different parameters and ports. |
| `g36.import.g36_sat_trim_respond` — G36 SAT trim/respond CDL import | pass; max_err=0; 5/5; no peer engine to compare; traces produced | unsupported; Unofficial Buildings.Controls.OBC.CDL.Reals.G36.TrimAndRespond is not in the OCE catalog or official CDL; official TrimAndRespond lives under Buildings.Controls.OBC.ASHRAE.G36.Generic with different parameters and ports. | unsupported; Unofficial Buildings.Controls.OBC.CDL.Reals.G36.TrimAndRespond is not in the OCE catalog or official CDL; official TrimAndRespond lives under Buildings.Controls.OBC.ASHRAE.G36.Generic with different parameters and ports. |
| `g36.import.min_outdoor_air_enable` — G36 min_outdoor_air_enable CDL import | pass; max_err=0; 8/8 | pass; max_err=0; 8/8 | pass; max_err=0; 8/8 |
| `g36.import.plant_enable` — G36 plant_enable CDL import | pass; max_err=0; 8/8 | pass; max_err=0; 8/8 | pass; max_err=0; 8/8 |
| `g36.import.single_zone_vav` — G36 single_zone_vav CDL import | pass; max_err=0; 8/8 | pass; max_err=0; 8/8 | pass; max_err=0; 8/8 |
| `g36.import.vav_cooling_only` — G36 vav_cooling_only CDL import | pass; max_err=0; 8/8 | pass; max_err=0; 8/8 | pass; max_err=0; 8/8 |
| `g36.import.vav_damper_min_flow` — G36 vav_damper_min_flow CDL import | pass; max_err=0; 8/8 | pass; max_err=0; 8/8 | pass; max_err=0; 8/8 |
| `g36.import.vav_reheat_terminal` — G36 vav_reheat_terminal CDL import | pass; max_err=0; 8/8 | pass; max_err=0; 8/8 | pass; max_err=0; 8/8 |

## Parity summary (case counts)

- **PyBog:** fail=2, pass=42
- **Open Control Engine:** fail=6, pass=36, unsupported=2
- **obc (NF CDL compiler JS):** fail=2, pass=37, skip=3, unsupported=2

## Known drift: `lbnl.reals.integrator_reset`

PyBog, OCE, and obc all disagree with the Dymola reference on the same instant: **t = 0.2 s** on `intWitRes1.y` (reference ≈ **−1.0**, model ≈ **−2.15**, max_abs ≈ **1.15** vs tolerance **0.001**). This is **not** a harness comparison bug: the same instant and magnitudes appear in the obc JS replay (also ~1.15 max error). The stored Dymola trace keeps integrating through **t = 0.2 s** and only applies the `SampleTrigger` reset on the **next** output sample (**t = 0.21 s** with `dt = 0.01`), while obc/PyBog/OCE apply a rising-edge reset when the trigger pulse is true at the **0.2 s** grid point—loading `y_reset_in` from the ramp one step early. The reference file is ground truth for parity bookkeeping but reflects Modelica event scheduling, not the discrete `SampleTrigger` semantics shared by the JS and PyBog simulators. Row is CI-exempt until trigger timing is aligned with the exporter or the reference is regenerated.

## Known drift: `lbnl.reals.derivative`

PyBog and obc run the official discrete `Reals.Derivative` update (explicit Euler on the filter state at the case `dt`) and agree with each other exactly. Both miss the continuous-time Dymola trace during the startup transient of `der2.y` (time constant `T = 0.1 s`), first at **t = 0.1 s**. Shrinking `dt` shrinks the error, which is the expected signature of time discretization rather than a mapping bug. OCE uses an implicit Euler filter and lands further from the reference. Row is CI-exempt for PyBog and obc.

## Status legend

- **pass** — checked instants are within tolerance. LBNL replay scales by the reference value (`abs(model-ref) <= tol * max(1.0, abs(ref))`); pairwise `cdl_import` cases (no Dymola reference) use `abs(a-b) <= tol * max(1.0, abs(a), abs(b))` with booleans exact; step fixtures use the fixture's absolute tolerance. When only one engine can run a case, pass means that engine produced traces (see the cell detail).
- **fail** — at least one instant out of tolerance
- **unsupported** — engine cannot run this case yet (see detail)
- **skip** — dependency not available in this run, or the case kind does not compare that engine (for example step-trace obc)
- **error** — harness or toolchain failure
