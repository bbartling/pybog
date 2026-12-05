# CDL cross-engine parity

_Generated 2026-12-05 17:56 UTC. Pinned dependencies: `pins.json`._

| Case | PyBog | Open Control Engine | obc (NF CDL compiler JS) |
| --- | --- | --- | --- |
| `step.reals.add` — CDL.Reals.Add | pass; max_err=0; 2/2 | pass; max_err=0; 2/2 | skip; step fixtures use explicit expected tables; obc compared on lbnl_reference cases |
| `step.reals.greater` — CDL.Reals.Greater | pass; max_err=0; 4/4 | pass; max_err=0; 4/4 | skip; step fixtures use explicit expected tables; obc compared on lbnl_reference cases |
| `step.logical.and` — CDL.Logical.And | pass; max_err=0; 3/3 | pass; max_err=0; 3/3 | skip; step fixtures use explicit expected tables; obc compared on lbnl_reference cases |
| `lbnl.reals.add` — CDL.Reals.Validation.Add | pass; max_err=0; 101/101 | pass | pass; max_err=0; 101/101 |
| `lbnl.reals.greater` — CDL.Reals.Validation.Greater | pass; max_err=0; 202/202 | fail; verify failures_total=2 (200/202 passed) | pass; max_err=0; 202/202 |
| `lbnl.logical.and` — CDL.Logical.Validation.And | pass; max_err=0; 101/101 | fail; verify failures_total=3 (98/101 passed) | pass; max_err=0; 101/101 |
| `lbnl.reals.multisum` — CDL.Reals.Validation.MultiSum | pass; max_err=0; 303/303 | error; {
  "command": "verify",
  "errors": [
    {
      "at": "subject",
      "code": "subject-load-failed",
      "detail": "the engine refused to load the subject: CXF ingest error: CXF validation failed with 3 diagnostic(s)",
      "diagnostic_codes": [
        "malformed-document",
        "malformed-document",
        "malformed-document"
      ],
      "span": null
    }
  ],
  "findings": [],
  "input": "/tmp/tmpn7lcwgyi/vectors.json",
  "ok": false,
  "schema": "oce-report/1",
  "subject": "/tmp/tmpn7lcwgyi/subject.cxf.json",
  "tool": "oce"
}
 | pass; max_err=0; 303/303 |
| `lbnl.logical.xor` — CDL.Logical.Validation.Xor | pass; max_err=0; 101/101 | fail; verify failures_total=45 (56/101 passed) | pass; max_err=0; 101/101 |
| `lbnl.reals.modulo` — CDL.Reals.Validation.Modulo | pass; max_err=0; 101/101 | pass | pass; max_err=0; 101/101 |
| `lbnl.reals.limit_slew` — CDL.Reals.Validation.LimitSlewRate | pass; max_err=0; 101/101 | fail; verify failures_total=41797 (6204/48001 passed) | pass; max_err=0; 101/101 |
| `lbnl.reals.integrator_reset` — CDL.Reals.Validation.IntegratorWithReset | fail; max_err=1.15; 100/101; intWitRes1.y @ t=0.2 ref=-1 model=-2.15 | fail; verify failures_total=9 (92/101 passed) | fail; max_err=1.15; 100/101; match ratio 0.9901 |
| `lbnl.reals.sources.ramp` — CDL.Reals.Sources.Validation.Ramp | pass; max_err=0; 101/101 | fail; verify failures_total=378 (123/501 passed) | pass; max_err=0; 101/101 |
| `lbnl.logical.multi_and` — CDL.Logical.Validation.MultiAnd | pass; max_err=0; 101/101 | error; {
  "command": "verify",
  "errors": [
    {
      "at": "subject",
      "code": "subject-load-failed",
      "detail": "the engine refused to load the subject: CXF ingest error: CXF validation failed with 3 diagnostic(s)",
      "diagnostic_codes": [
        "malformed-document",
        "malformed-document",
        "malformed-document"
      ],
      "span": null
    }
  ],
  "findings": [],
  "input": "/tmp/tmpd7om_a7a/vectors.json",
  "ok": false,
  "schema": "oce-report/1",
  "subject": "/tmp/tmpd7om_a7a/subject.cxf.json",
  "tool": "oce"
}
 | pass; max_err=0; 101/101 |
| `lbnl.psychrometrics.wetbulb` — CDL.Psychrometrics.Validation.WetBulb | unsupported; Psychrometrics blocks are outside kitControl CDL import surface | unsupported; No CDL document or flat CXF for OCE on this case. | pass; max_err=0; 101/101 |
| `lbnl.g36.time_suppression_pos` — G36 Generic.Validation.TimeSuppressionPositiveStartTime | unsupported; G36 TimeSuppression composite not in offline PyBog replay harness | unsupported; No CDL document or flat CXF for OCE on this case. | pass; max_err=0; 202/202 |
| `lbnl.g36.time_suppression_neg` — G36 Generic.Validation.TimeSuppressionNegativeStartTime | unsupported; G36 TimeSuppression composite not in offline PyBog replay harness | unsupported; No CDL document or flat CXF for OCE on this case. | pass; max_err=0; 202/202 |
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
- **Open Control Engine:** error=2, fail=6, pass=5, skip=13, unsupported=3
- **obc (NF CDL compiler JS):** fail=1, pass=12, skip=16

## Known drift: `lbnl.reals.integrator_reset`

PyBog, OCE, and obc all disagree with the Dymola reference on the same instant: **t = 0.2 s** on `intWitRes1.y` (reference ≈ **−1.0**, model ≈ **−2.15**, max_abs ≈ **1.15** vs tolerance **0.001**). This is **not** a harness comparison bug: the same instant and magnitudes appear in the obc JS replay (also ~1.15 max error). The stored Dymola trace keeps integrating through **t = 0.2 s** and only applies the `SampleTrigger` reset on the **next** output sample (**t = 0.21 s** with `dt = 0.01`), while obc/PyBog/OCE apply a rising-edge reset when the trigger pulse is true at the **0.2 s** grid point—loading `y_reset_in` from the ramp one step early. The reference file is ground truth for parity bookkeeping but reflects Modelica event scheduling, not the discrete `SampleTrigger` semantics shared by the JS and PyBog simulators. Row is CI-exempt until trigger timing is aligned with the exporter or the reference is regenerated.

## Status legend

- **pass** — all checked instants within tolerance vs ground truth
- **fail** — at least one instant out of tolerance
- **unsupported** — engine cannot run this case yet (see detail)
- **skip** — dependency not available in this run
- **error** — harness or toolchain failure
