# CDL-generated kitControl wire sheets

`.bog` files here are compiled from [CDL-JSON](sources/README.md) sequences via `bog_builder.cdl.import_cdl_json`. Open them in Niagara Workbench to review left-to-right layout (inputs → logic → outputs).

Regenerate:

```bash
python examples/cdl_bogs/build_cdl_bogs.py
```

| File | Source JSON | Sequence | Gaps |
|------|-------------|----------|------|
| `reals_add.bog` | `sources/reals_add.json` | CDL `Reals.Add` elementary | — |
| `reals_greater.bog` | `sources/reals_greater.json` | CDL `Reals.Greater` vs constant | — |
| `logical_and.bog` | `sources/logical_and.json` | CDL `Logical.And` | — |
| `g36_sat_oat_reset.bog` | `sources/g36_sat_oat_reset.json` | G36-style SAT reset from OAT (`Reals.Line` → `Reset`) | No **Trim and Respond** (`CDL.Reals.G36.TrimAndRespond` unsupported) |
| `duct_static_oat_reset.bog` | `sources/duct_static_oat_reset.json` | G36-style duct static reset from OAT | No trim/respond; no rate limiting |
| `vav_damper_min_flow.bog` | `sources/vav_damper_min_flow.json` | VAV minimum-flow enable | Simplified cooling/damper logic only |
| `economizer_free_cool.bog` | `sources/economizer_free_cool.json` | Economizer free-cooling compare | No mixed-air/enthalpy logic |
| `min_outdoor_air_enable.bog` | `sources/min_outdoor_air_enable.json` | Minimum OA when fan + schedule | No airflow measurement |

Full block mapping: [docs/CDL_COVERAGE.md](../../docs/CDL_COVERAGE.md).