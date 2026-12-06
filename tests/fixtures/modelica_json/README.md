# modelica-json fixture

A subset of the `modelica-json -o json` output for `Buildings.Controls.OBC.ASHRAE.G36` (Modelica Buildings Library v14.0.0, modelica-json 9f6ec3d; pins in `tools/g36_official/pins.json`). It holds the classes needed to flatten `Generic.TimeSuppression`, `Generic.TrimAndRespond` and `AHUs.MultiZone.VAV.SetPoints.OutdoorAirFlow.ASHRAE62_1.AHU`, plus their validation models. `tests/test_flatten.py` uses it.

The JSON is derived from the Modelica Buildings Library (license: `LICENSE-modelica-buildings.html`) by modelica-json (license: `LICENSE-modelica-json.md`).