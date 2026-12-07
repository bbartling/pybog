# CDL-JSON sequence sources

These CDL-JSON documents follow the structure produced by [LBNL modelica-json](https://github.com/lbl-srg/modelica-json) (ASHRAE Standard 231). **`elementary/`** and **`importer_fixtures/`** are produced by `generate_elementary_sources.py` (run automatically from `build_cdl_bogs.py`). `importer_fixtures/` holds small hand-written importer fixtures, not official Guideline 36 sequences. **`official/`** holds the official sequences of the Modelica Buildings Library, flattened by `tools/g36_official/sweep.py flatten` (see [docs/making-cdl.md](../../../docs/making-cdl.md)).

**License:** modelica-json is part of the OpenBuildingControl tooling ecosystem maintained by Lawrence Berkeley National Laboratory. When exporting from the upstream parser, retain its license and attribution files alongside vendored JSON.

**Gaps:** what each official sequence still needs is listed in [docs/g36-official-sweep.md](../../../docs/g36-official-sweep.md).