# Data sources and licenses

## LBNL Modelica Buildings Library reference traces

Vendored files under `references/` are excerpted from:

- Repository: https://github.com/lbl-srg/modelica-buildings
- Path: `Buildings/Resources/ReferenceResults/Dymola/`
- License: BSD 3-Clause (see modelica-buildings `LICENSE`).

Some filenames follow the short form used in normalframework/obc’s `test/reference/` (for example `CDL_Reals_Validation_MultiSum.txt`). Additional elementary cases use the long Dymola export names where noted in `references/README.md`.

## modelica-json (CDL / CXF JSON)

CDL-JSON structure in step fixtures follows the style produced by:

- https://github.com/lbl-srg/modelica-json (`test/FromModelica`)
- License: Modified 3-clause BSD (`LICENSE.md`).

PyBog’s importer consumes a **minimal** slice of that shape; full modelica-json CXF is not required to run step traces.

## Third-party engines (read-only)

| Engine | Repository | Pin | License |
| --- | --- | --- | --- |
| Open Control Engine | https://github.com/jscott3201/open-control-engine | `v0.7.0` (`pins.json`) | Apache-2.0 OR MIT |
| obc | https://github.com/normalframework/obc | `pins.json` commit | ISC (tool); Buildings CXF content BSD-3-Clause |

No issues, pull requests, or comments are opened on those repositories from this project; pins are fetched read-only in CI.