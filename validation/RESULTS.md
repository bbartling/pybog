# CDL cross-engine parity

_Generated 2026-12-05 17:01 UTC. Pinned dependencies: `pins.json`._

| Case | PyBog | Open Control Engine | obc (NF CDL compiler JS) |
| --- | --- | --- | --- |
| `step.reals.add` — CDL.Reals.Add | pass; max_err=0; 2/2 | skip; OCE_BIN not set (local quick mode) | skip; step fixtures use explicit expected tables; obc compared on lbnl_reference cases |
| `step.reals.greater` — CDL.Reals.Greater | pass; max_err=0; 4/4 | skip; OCE_BIN not set (local quick mode) | skip; step fixtures use explicit expected tables; obc compared on lbnl_reference cases |
| `step.logical.and` — CDL.Logical.And | pass; max_err=0; 3/3 | skip; OCE_BIN not set (local quick mode) | skip; step fixtures use explicit expected tables; obc compared on lbnl_reference cases |
| `lbnl.reals.add` — CDL.Reals.Validation.Add | unsupported; Validation model uses internal Ramp sources; PyBog CDL importer does not compile composite sequences yet. | skip; OCE_BIN not set | skip; OBC_ROOT not set (clone normalframework/obc at pins.json commit) |
| `lbnl.reals.greater` — CDL.Reals.Validation.Greater | unsupported; Composite validation model (Ramp/Sin sources, hysteresis). | skip; OCE_BIN not set | skip; OBC_ROOT not set (clone normalframework/obc at pins.json commit) |
| `lbnl.logical.and` — CDL.Logical.Validation.And | unsupported; Composite validation model with internal pulse sources. | skip; OCE_BIN not set | skip; OBC_ROOT not set (clone normalframework/obc at pins.json commit) |
| `lbnl.reals.multisum` — CDL.Reals.Validation.MultiSum | unsupported; MultiSum block is not mapped in PyBog CDL importer. | skip; OCE_BIN not set | skip; OBC_ROOT not set (clone normalframework/obc at pins.json commit) |
| `lbnl.logical.xor` — CDL.Logical.Validation.Xor | unsupported; Xor is mapped but composite validation harness not wired for PyBog. | skip; OCE_BIN not set | skip; OBC_ROOT not set (clone normalframework/obc at pins.json commit) |
| `lbnl.g36.time_suppression_pos` — G36 Generic.Validation.TimeSuppressionPositiveStartTime | unsupported; Guideline 36 composite sequence not in PyBog CDL importer. | skip; OCE_BIN not set | skip; OBC_ROOT not set (clone normalframework/obc at pins.json commit) |

## Status legend

- **pass** — all checked instants within tolerance vs ground truth
- **fail** — at least one instant out of tolerance
- **unsupported** — engine cannot run this case yet (see detail)
- **skip** — dependency not available in this run
- **error** — harness or toolchain failure
