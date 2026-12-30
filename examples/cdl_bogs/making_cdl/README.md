# Making CDL: worked example

A new CDL block written for [https://bbartling.github.io/pybog/writing-cdl.html](../../../https://bbartling.github.io/pybog/writing-cdl.html): zone
cooling with a 76/78 degF deadband (`ZoneCoolingThermostat`).

- `PyBogExamples/ZoneCoolingThermostat.mo`: the CDL block (Modelica).
- `modelica_json/`: `modelica-json -o json` output for it and the CDL classes it uses
  (Modelica Buildings Library v14.0.0, modelica-json 9f6ec3d). The absolute source
  path modelica-json records is removed; `checksum` is the MD5 of the `.mo` file.
- `cxf/`: `modelica-json -o cxf --elementary -p` output for the block, from the same
  versions. `pybog convert` reads it directly.
- `../sources/making_cdl/zone_cooling_thermostat.json`: the flattened document that
  `examples/cdl_bogs/build_cdl_bogs.py` turns into `making_cdl/zone_cooling_thermostat.bog`.

`tests/test_making_cdl.py` checks in CI that the JSON matches the `.mo` file, that
flattening it gives the committed document, that the document imports under the
`commissioning` policy and saves, and that the CXF file builds the same wire sheet.

The CDL class JSON is derived from the Modelica Buildings Library (license:
`tests/fixtures/modelica_json/LICENSE-modelica-buildings.html`) by modelica-json
(license: `tests/fixtures/modelica_json/LICENSE-modelica-json.md`).

## Engineering requirement builds

`requirements/` holds independent cases for `pybog build`. A passing build writes
`niagara/*.bog` only after OpenModelica compilation, the requirement trace, CDL
validation, CXF export, and offline archive checks. Niagara BogCheck and station
runtime stay `NOT RUN`.

These sequences wrote a commissioning archive on the local linux/amd64 image:

- `ZoneCoolingThermostat`, `HeatCoolInterlock`
- `SupplyAirReset`, `FanStartDelay`, `OccupiedCoolingSetpoint`
- `EconomizerEnable`, `VavCoolingDamper`
- the official Buildings class `Buildings.Controls.OBC.ASHRAE.G36.AHUs.SingleZone.VAV.SetPoints.ReturnFan`

`FanProofAlarm` uses `Logical.Proof`. Its requirement cases passed in simulation,
and commissioning export refused the archive because `cdlSim:Proof` has no stock
Niagara block. The official Guideline 36 economizer enable subsequences stay
unqualified where the commissioning policy rejects a block.