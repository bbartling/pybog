# Making CDL: from the Modelica Buildings Library to a `.bog`

This is the whole path a control sequence takes in PyBog: CDL in the LBNL Modelica Buildings Library, JSON from modelica-json, a flat document from the PyBog flattener, then the importer, BogCheck and the cross-engine checks. Versions are pinned in [`tools/g36_official/pins.json`](../tools/g36_official/pins.json).

| Tool | Pin |
| --- | --- |
| Modelica Buildings Library | v14.0.0 (`ad48324b`) |
| modelica-json | `9f6ec3d` |
| Node.js | 20 or newer |

## 1. Get the CDL

CDL (ASHRAE Standard 231P) blocks and the Guideline 36 sequences live in `Buildings/Controls/OBC` of the Modelica Buildings Library. A sparse checkout of that folder is enough:

```bash
git clone --filter=blob:none --no-checkout https://github.com/lbl-srg/modelica-buildings.git mbl
cd mbl
git sparse-checkout set Buildings/Controls/OBC
git checkout v14.0.0      # ad48324b
cd ..
```

## 2. Convert Modelica to JSON with modelica-json

```bash
git clone https://github.com/lbl-srg/modelica-json.git
cd modelica-json
git checkout 9f6ec3d
npm install --save        # on Windows: InstallOnWindows.bat does the same
cd ..
```

modelica-json looks up classes on `MODELICAPATH`. Point it at the library checkout, then convert the Guideline 36 package (about a minute; it also writes every CDL class the sequences use):

```bash
export MODELICAPATH=$PWD/mbl                  # PowerShell: $env:MODELICAPATH = "$PWD\mbl"
node modelica-json/app.js -i mbl/Buildings/Controls/OBC/ASHRAE/G36 -o json -d mj-out
```

The output is one JSON file per class under `mj-out/json/`, at the path of the class name.

## 3. Flatten

modelica-json keeps the class hierarchy: composite blocks, parameters as expressions, conditional and array instances. The PyBog importer reads a flat document instead, with elementary CDL blocks, numeric parameters and point-to-point connections. `bog_builder.cdl.flatten` does that conversion:

- parameter values come from the instantiating modification, else the declared default. The first LBNL validation model that uses the class supplies its parameters (`--defaults` skips this).
- conditional instances whose condition is false are removed.
- array instances and array ports are expanded (`u[3]` becomes `u3`).
- composite blocks are expanded down to elementary CDL blocks, and connector nets are resolved to driver-to-sink connections.
- `Utilities.Assert` instances are dropped (they have no outputs).

One class:

```bash
python -m bog_builder.cdl.flatten mj-out/json Buildings.Controls.OBC.ASHRAE.G36.Generic.AirEconomizerHighLimits -o air_economizer_high_limits.json
```

Every Guideline 36 block class (writes `examples/cdl_bogs/sources/official/`, then the pass counts in [g36-official-sweep.md](g36-official-sweep.md)):

```bash
python tools/g36_official/sweep.py flatten --modelica-json mj-out/json
python tools/g36_official/sweep.py report
```

Each flattened document records the class (`cdl_class`) and its provenance: library and modelica-json versions, where the parameters came from, and any parameter that had no value anywhere and got a placeholder.

## 4. Import: exploratory or commissioning

```python
import json
from bog_builder.cdl import import_cdl_json

doc = json.load(open("air_economizer_high_limits.json"))
builder = import_cdl_json(doc)                          # exploratory (default)
builder.save("air_economizer_high_limits.bog")
strict = import_cdl_json(doc, policy="commissioning")   # raises CommissioningExportError on any known difference
```

- **exploratory** writes an archive even when some blocks are stock stand-ins. The wire-sheet dev note lists every stand-in under `APPROXIMATION`.
- **commissioning** refuses any sequence with a blocking finding (stand-in, dropped parameter, behavior not demonstrated) and names each one.

Both policies refuse a CDL class with no kitControl mapping. Details are in [export-policy.md](export-policy.md).

To build every example source (elementary blocks, importer fixtures and the official sequences) into one folder:

```bash
python examples/cdl_bogs/build_cdl_bogs.py -o out/
```

Official sequences that do not import yet are reported as `SKIPPED` and do not fail the build.

## 5. Check the archive, then the logic

- **BogCheck** decodes each archive in a local Niagara 4.15 runtime. It checks types, slots and links only, not station behavior ([tools/bogcheck](../tools/bogcheck/README.md)):

  ```powershell
  tools/bogcheck/run.ps1 -NiagaraHome C:\Niagara\Niagara-4.15 -Target out -OutDir bogcheck-out
  ```

- **Cross-engine validation** replays CDL documents in PyBog, the Open Control Engine and the obc compiler. Where LBNL publishes a Dymola reference trace, each engine is compared against it ([validation/README.md](../validation/README.md)):

  ```bash
  python -m validation.harness
  ```

Neither check replaces commissioning on a station; see [headless-validation.md](headless-validation.md).