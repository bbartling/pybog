# CXF corpus

modelica-json CXF output, kept as modelica-json wrote it. `tests/cdl/test_cxf_corpus.py` runs `import_cxf` and the graph view on it. The counts are in [`docs/cxf-corpus.md`](../../../docs/cxf-corpus.md), which `python tools/cxf/corpus.py report` writes from `corpus.json`.

There is one directory per form of CXF. Under each, the files are at the path modelica-json gives a class: `Buildings/Controls/OBC/.../Name.jsonld`, and `package.jsonld` for a package of constants.

## `s231/`

`S231:` terms and `ex:` names. This is the whole output of four commands, run with modelica-json `9f6ec3d` and Modelica Buildings Library v14.0.0 (pins in `tools/cxf/pins.json`), with `MODELICAPATH` set to the library checkout:

```bash
P=Buildings.Controls.OBC
node app.js -i $P.ASHRAE.G36.AHUs.MultiZone.VAV.SetPoints.SupplyFan -o cxf --elementary -d OUT
node app.js -i $P.ASHRAE.G36.AHUs.MultiZone.VAV.SetPoints.PlantRequests -o cxf --elementary -d OUT
node app.js -i $P.UnitConversions.From_degC -o cxf --elementary -d OUT
node app.js -i $P.ASHRAE.G36.Types.OperationModes -o cxf --elementary -d OUT
cp -r OUT/cxf/Buildings tests/fixtures/cxf_corpus/s231/
```

modelica-json writes the classes a sequence uses next to it, but not a package of constants a parameter refers to. `SupplyFan` reads `G36.Types.OperationModes`, so the last command writes that package.

## `s231p/`

`S231P:` terms and full IRIs. The files are copied unchanged from `cxf/modelica-buildings/` of the obc checkout pinned in `validation/pins.json`; that checkout does not record which modelica-json revision wrote them. `tools/cxf/corpus.py collect` copies the named classes and every file they use:

```bash
P=Buildings.Controls.OBC
python tools/cxf/corpus.py collect --from OBC/cxf/modelica-buildings --to tests/fixtures/cxf_corpus/s231p \
    $P.ASHRAE.G36.AHUs.MultiZone.VAV.SetPoints.SupplyTemperature \
    $P.ASHRAE.G36.AHUs.SingleZone.VAV.SetPoints.ReturnFan \
    $P.ASHRAE.G36.ThermalZones.ZoneStates \
    $P.ASHRAE.G36.Generic.Validation.TrimAndRespond \
    $P.CDL.Reals.Sources.Validation.Constant
```

## `corpus.json`

For each form, the sequences the tests import. `parameters` are the values given to a sequence: the ones the library leaves unset and, for a sequence with an `official` document, the ones its validation model sets. `official` names the flattened CDL-JSON document in `examples/cdl_bogs/sources/official/` that the imported document is compared with. `not_written` is the reason no archive is saved for a sequence that is kept to show that refusal.

## License

The files are derived from the Modelica Buildings Library (license: [`../modelica_json/LICENSE-modelica-buildings.html`](../modelica_json/LICENSE-modelica-buildings.html)) by modelica-json (license: [`../modelica_json/LICENSE-modelica-json.md`](../modelica_json/LICENSE-modelica-json.md)).
