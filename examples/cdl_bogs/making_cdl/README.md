# Making CDL: worked example

A new CDL block written for [docs/making-cdl.md](../../../docs/making-cdl.md):
run an exhaust fan when the space is occupied and warm, with a 76/78 degF
deadband so it does not short-cycle.

- `PyBogExamples/ExhaustFanEnable.mo`: the CDL block (Modelica).
- `modelica_json/`: `modelica-json -o json` output for it and the CDL classes it uses
  (Modelica Buildings Library v14.0.0, modelica-json 9f6ec3d). The absolute source
  path modelica-json records is removed; `checksum` is the MD5 of the `.mo` file.
- `cxf/`: `modelica-json -o cxf --elementary -p` output for the block, from the same
  versions. `pybog convert` reads it directly.
- `../sources/making_cdl/exhaust_fan_enable.json`: the flattened document that
  `examples/cdl_bogs/build_cdl_bogs.py` turns into `making_cdl/exhaust_fan_enable.bog`.

`tests/test_making_cdl.py` checks in CI that the JSON matches the `.mo` file, that
flattening it gives the committed document, that the document imports under the
`commissioning` policy and saves, and that the CXF file builds the same wire sheet.

The CDL class JSON is derived from the Modelica Buildings Library (license:
`tests/fixtures/modelica_json/LICENSE-modelica-buildings.html`) by modelica-json
(license: `tests/fixtures/modelica_json/LICENSE-modelica-json.md`).
