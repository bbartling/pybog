# CDL-JSON sequence sources

These CDL-JSON documents follow the structure produced by [LBNL modelica-json](https://github.com/lbl-srg/modelica-json) (ASHRAE Standard 231). **`elementary/`** and **`g36/`** are produced by `generate_elementary_sources.py` (run automatically from `build_cdl_bogs.py`). Matching CXF JSON-LD for **`g36/`** lives under **`cxf/g36/`** (see [docs/CXF.md](../../../docs/CXF.md) and `tools/cxf/generate_g36_cxf_fixtures.py`). Prefer importing CXF with `bog_builder.cdl.import_cxf`; CDL-JSON remains supported via `import_cdl_json`.

**License:** modelica-json is part of the OpenBuildingControl tooling ecosystem maintained by Lawrence Berkeley National Laboratory. When exporting from the upstream parser, retain its license and attribution files alongside vendored JSON.

**Gap markers:** Sequences that require `CDL.Reals.G36.TrimAndRespond` or `CDL.Reals.Hysteresis` note the gap in the parent [README](../README.md); those blocks are not imported automatically.