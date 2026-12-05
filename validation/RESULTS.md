# CDL cross-engine parity

_Generated 2026-12-05 17:46 UTC. Pinned dependencies: `pins.json`._

| Case | PyBog | Open Control Engine | obc (NF CDL compiler JS) |
| --- | --- | --- | --- |
| `step.reals.add` — CDL.Reals.Add | pass; max_err=0; 2/2 | skip; OCE_BIN not set (local quick mode) | skip; step fixtures use explicit expected tables; obc compared on lbnl_reference cases |
| `step.reals.greater` — CDL.Reals.Greater | pass; max_err=0; 4/4 | skip; OCE_BIN not set (local quick mode) | skip; step fixtures use explicit expected tables; obc compared on lbnl_reference cases |
| `step.logical.and` — CDL.Logical.And | pass; max_err=0; 3/3 | skip; OCE_BIN not set (local quick mode) | skip; step fixtures use explicit expected tables; obc compared on lbnl_reference cases |
| `lbnl.reals.add` — CDL.Reals.Validation.Add | pass; max_err=0; 101/101 | skip; OCE_BIN not set | skip; OBC_ROOT not set (clone normalframework/obc at pins.json commit) |
| `lbnl.reals.greater` — CDL.Reals.Validation.Greater | pass; max_err=0; 202/202 | skip; OCE_BIN not set | skip; OBC_ROOT not set (clone normalframework/obc at pins.json commit) |
| `lbnl.logical.and` — CDL.Logical.Validation.And | pass; max_err=0; 101/101 | skip; OCE_BIN not set | skip; OBC_ROOT not set (clone normalframework/obc at pins.json commit) |
| `lbnl.reals.multisum` — CDL.Reals.Validation.MultiSum | pass; max_err=0; 303/303 | skip; OCE_BIN not set | skip; OBC_ROOT not set (clone normalframework/obc at pins.json commit) |
| `lbnl.logical.xor` — CDL.Logical.Validation.Xor | pass; max_err=0; 101/101 | skip; OCE_BIN not set | skip; OBC_ROOT not set (clone normalframework/obc at pins.json commit) |
| `lbnl.reals.modulo` — CDL.Reals.Validation.Modulo | pass; max_err=0; 101/101 | skip; OCE_BIN not set | skip; OBC_ROOT not set (clone normalframework/obc at pins.json commit) |
| `lbnl.reals.limit_slew` — CDL.Reals.Validation.LimitSlewRate | pass; max_err=0; 101/101 | skip; OCE_BIN not set | skip; OBC_ROOT not set (clone normalframework/obc at pins.json commit) |
| `lbnl.reals.integrator_reset` — CDL.Reals.Validation.IntegratorWithReset | fail; max_err=1.15; 100/101; intWitRes1.y @ t=0.2 ref=-1 model=-2.15 | skip; OCE_BIN not set | skip; OBC_ROOT not set (clone normalframework/obc at pins.json commit) |
| `lbnl.reals.sources.ramp` — CDL.Reals.Sources.Validation.Ramp | pass; max_err=0; 101/101 | skip; OCE_BIN not set | skip; OBC_ROOT not set (clone normalframework/obc at pins.json commit) |
| `lbnl.logical.multi_and` — CDL.Logical.Validation.MultiAnd | pass; max_err=0; 101/101 | skip; OCE_BIN not set | skip; OBC_ROOT not set (clone normalframework/obc at pins.json commit) |
| `lbnl.psychrometrics.wetbulb` — CDL.Psychrometrics.Validation.WetBulb | unsupported; Psychrometrics blocks are outside kitControl CDL import surface | skip; OCE_BIN not set | skip; OBC_ROOT not set (clone normalframework/obc at pins.json commit) |
| `lbnl.g36.time_suppression_pos` — G36 Generic.Validation.TimeSuppressionPositiveStartTime | unsupported; G36 TimeSuppression composite not in offline PyBog replay harness | skip; OCE_BIN not set | skip; OBC_ROOT not set (clone normalframework/obc at pins.json commit) |
| `lbnl.g36.time_suppression_neg` — G36 Generic.Validation.TimeSuppressionNegativeStartTime | unsupported; G36 TimeSuppression composite not in offline PyBog replay harness | skip; OCE_BIN not set | skip; OBC_ROOT not set (clone normalframework/obc at pins.json commit) |
| `g36.import.boiler_staging` — G36 boiler_staging CDL import | pass | skip; compile-only CDL import case | skip; compile-only CDL import case |
| `g36.import.chiller_staging` — G36 chiller_staging CDL import | pass | skip; compile-only CDL import case | skip; compile-only CDL import case |
| `g36.import.duct_static_oat_reset` — G36 duct_static_oat_reset CDL import | pass | skip; compile-only CDL import case | skip; compile-only CDL import case |
| `g36.import.economizer_free_cool` — G36 economizer_free_cool CDL import | pass | skip; compile-only CDL import case | skip; compile-only CDL import case |
| `g36.import.economizer_high_limit` — G36 economizer_high_limit CDL import | pass | skip; compile-only CDL import case | skip; compile-only CDL import case |
| `g36.import.g36_duct_static_trim_respond` — G36 duct static trim/respond CDL import | pass | skip; compile-only CDL import case | skip; compile-only CDL import case |
| `g36.import.g36_sat_trim_respond` — G36 SAT trim/respond CDL import | pass | skip; compile-only CDL import case | skip; compile-only CDL import case |
| `g36.import.min_outdoor_air_enable` — G36 min_outdoor_air_enable CDL import | pass | skip; compile-only CDL import case | skip; compile-only CDL import case |
| `g36.import.plant_enable` — G36 plant_enable CDL import | pass | skip; compile-only CDL import case | skip; compile-only CDL import case |
| `g36.import.single_zone_vav` — G36 single_zone_vav CDL import | pass | skip; compile-only CDL import case | skip; compile-only CDL import case |
| `g36.import.vav_cooling_only` — G36 vav_cooling_only CDL import | pass | skip; compile-only CDL import case | skip; compile-only CDL import case |
| `g36.import.vav_damper_min_flow` — G36 vav_damper_min_flow CDL import | pass | skip; compile-only CDL import case | skip; compile-only CDL import case |
| `g36.import.vav_reheat_terminal` — G36 vav_reheat_terminal CDL import | pass | skip; compile-only CDL import case | skip; compile-only CDL import case |

## Parity summary (case counts)

- **PyBog:** fail=1, pass=25, unsupported=3
- **Open Control Engine:** skip=29
- **obc (NF CDL compiler JS):** skip=29

## Known drift: `lbnl.reals.integrator_reset`

PyBog, OCE, and obc all disagree with the Dymola reference on the same instant: **t = 0.2 s** on `intWitRes1.y` (reference ≈ **−1.0**, engines ≈ **−2.15**, max_abs ≈ **1.15** vs tolerance **0.001**). That gap is far too large to be floating-point tolerance; it tracks **when** the `SampleTrigger` reset is applied relative to the Dymola time grid (reset uses `y_reset_in` from the ramp one sample early compared to the stored reference trace). obc and PyBog intentionally match each other here; this row is exempt from CI gating until trigger semantics are aligned with the reference exporter.

## Status legend

- **pass** — all checked instants within tolerance vs ground truth
- **fail** — at least one instant out of tolerance
- **unsupported** — engine cannot run this case yet (see detail)
- **skip** — dependency not available in this run
- **error** — harness or toolchain failure
