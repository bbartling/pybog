# Conversational agent workflow

## Mandatory default

1. **Modelica CDL + `pybog build`** for every new sequence (requirements + check model when used).
2. **Re-doing a `.bog`:** keep working in CDL—swap to exact/approximate-mapped blocks, restructure, re-run build; do not drop to Python on the first export failure.
3. **Python `BogFolderBuilder` (last resort):** if the human is still stuck after several CDL revision rounds, or the logic cannot be CDL, the agent may **offer** hand-wired Python. Explain why and that it is no longer traceable to / simulated from the CDL source and loses the CDL fidelity record (DevNote, export diagnostics). Proceed only after the human agrees. Maintainers, tests, and the CDL importer still use the builder API internally.

Engineering work starts from Modelica CDL. A technician can ask for a sequence in ordinary language. The agent inspects the local environment, writes a reviewable `.mo` file and an independent requirement file, and runs `pybog build`. The technician does not need to operate OpenModelica, modelica-json, or the CXF importer. The source, requirements, and engineering report stay available for review.

```bash
pybog doctor
pybog build examples/cdl_bogs/making_cdl/PyBogExamples/ExhaustFanEnable.mo \
  -o build/exhaust-fan \
  --requirements examples/cdl_bogs/making_cdl/requirements/exhaust_fan_enable.json \
  --check-model examples/cdl_bogs/making_cdl/PyBogExamples/ExhaustFanEnableCheck.mo \
  --delivery
```

Use **`--delivery`** when the build is meant for a technician handoff: it requires PASS on independent functional testing and the reference simulation. Omit `--delivery` only for exploratory iteration (report `build_mode` is `exploratory` / unverified).

On Windows, the same build can be started with `toolchain\windows\Invoke-PyBog.ps1`. Docker Desktop runs the Linux toolchain. Niagara Workbench stays on the Windows host. A missing compiler, a failed requirement, or an unsupported Niagara mapping stops the build. The agent does not replace that failure with a hand-wired Python sheet and call it verified.

Direct `import_cdl_json` / `import_cxf` / hand-wired `BogFolderBuilder` scripts below are **maintainer and advanced** paths (library work, one-off glue, examples). They are not the default when a technician asks for a sequence.

Requirement files for the worked sequences are in `examples/cdl_bogs/making_cdl/requirements/`. An economizer enable, a cooling-only VAV damper, and the official single-zone return-fan subsequence have passed that engineering build on linux/amd64. `FanProofAlarm` can be simulated, and commissioning export refuses it because `Logical.Proof` has no stock Niagara block. Do not present that sequence as a qualified archive. Official Guideline 36 economizer enable and the full VAV controllers stay unqualified where the commissioning policy rejects a block.

You can prototype wire sheets by uploading this repository to a coding agent (e.g. ChatGPT Agent mode), describing the control sequence in natural language, and iterating until a valid `.bog` is produced.

After a `.bog` is generated, follow the validation ladder in **[station-parse-check.md](station-parse-check.md)**. The optional **live station parse check** is always a conversation with the human (Workbench paste or permitted `station.exe` on a throwaway station)—never automatic on production.

## Three paths

An agent picks one of three paths for each request, in this order:

1. **Official CDL sequence.** If an official sequence from the Modelica Buildings Library (OBC CDL, ASHRAE Guideline 36) fits, import its flattened CDL-JSON from `examples/cdl_bogs/sources/official/` with `bog_builder.cdl.import_cdl_json`. [g36-official-sweep.md](g36-official-sweep.md) lists which sequences import today. Alternatively translate with [modelica-json](https://github.com/lbl-srg/modelica-json) to CXF (`-o cxf --elementary`) and import with `import_cxf`. Do not re-implement it by hand.
2. **New CDL.** For anything non-trivial (memory, deadbands, timers, resets, staging, modes, PID), write a small CDL sequence and import it. Prefer Modelica/CDL → modelica-json CXF → `import_cxf`. CDL-JSON in the format of `examples/cdl_bogs/sources/` is a secondary path via `import_cdl_json`. CDL can be simulated and compared with reference results; hand-wired Python cannot. See [CXF.md](CXF.md).
3. **Plain Python (last resort).** See step 3 above. When used: simple glue only unless the human accepted a larger hand-wired sheet.

Every wire sheet gets a developer note, a `b:WsTextBlock` named `DevNote`. `import_cdl_json` writes it automatically (what the sequence does, its inputs and outputs, how each block maps to kitControl, and any approximation). The agent adds the original request and anything a technician must know with `builder.append_text_note(text)`. A plain-Python script calls `builder.set_text_note(text)` once.

**The honest limit:** the logic has to fit stock kitControl blocks. When the importer reports a blocking finding, or `policy="commissioning"` refuses the export, the agent says so and stops. It does not swap in a lookalike block. Nothing under `archive/` is used: those are retired, unvalidated hand-written sequences.

When the human’s goal is a Niagara `.bog`, read [`cdl-kitcontrol-glossary.md`](cdl-kitcontrol-glossary.md) and [`kitcontrol-coverage.md`](kitcontrol-coverage.md) while choosing CDL blocks. Prefer **exact** or **approximate** mappings. **Simulation-only** blocks (coverage table: *offline only*) may pass Modelica simulation but have no stock `kitControl` block—they will not behave as designed on **any** Niagara station. Do not use “offline” alone in chat; a disconnected laptop station is not what “simulation-only” means. After `pybog build`, repeat **approximate** and **simulation-only** classes using glossary wording (end-of-build fidelity summary and DevNote).

If the human asks you to change an existing generated `.bog`, read its **DevNote** on the wiresheet (or decode the archive) and/or re-import the source with `policy="exploratory"` to list `export_diagnostics` before you edit. State approximate and simulation-only blocks explicitly first.

## Worked example: plain English to CDL to `.bog`

Request: *"Run the exhaust fan when the space is occupied and the space temperature is high. Start it above 78 degF and stop it below 76 degF so it does not short-cycle."*

The deadband has memory, so this is path 2. The agent writes the CDL as two blocks: `Reals.Hysteresis` (`uLow=76`, `uHigh=78`) on the zone temperature, and `Logical.And` with the occupancy input.

```python
from bog_builder.cdl import import_cdl_json

CDL = "Buildings.Controls.OBC.CDL"
doc = {
    "name": "exhaust_fan_enable",
    "inputs": [
        {"name": "TZon", "type": "real", "default": 74.0},
        {"name": "uOcc", "type": "boolean", "default": False},
    ],
    "outputs": [{"name": "yFan", "type": "boolean"}],
    "blocks": [
        {"id": "hysTZon", "class": f"{CDL}.Reals.Hysteresis",
         "parameters": {"uLow": 76.0, "uHigh": 78.0}},
        {"id": "andOcc", "class": f"{CDL}.Logical.And", "parameters": {}},
    ],
    "connections": [
        {"from": "TZon", "to": "hysTZon.u"},
        {"from": "hysTZon", "to": "andOcc.u1"},
        {"from": "uOcc", "to": "andOcc.u2"},
        {"from": "andOcc", "to": "yFan"},
    ],
}
builder = import_cdl_json(doc, policy="commissioning")  # refuses known blocking differences
builder.append_text_note("Request: run the exhaust fan when occupied and warm "
                         "(on above 78 degF, off below 76 degF).")
builder.save("exhaust_fan_enable.bog")
```

The full script is [`examples/cdl_bogs/agent_worked_example.py`](../examples/cdl_bogs/agent_worked_example.py), and the test suite builds it on every run. Open the `.bog` in Workbench and the `DevNote` text block explains the sheet.

## Typical flow

1. **Upload** a zip of the project (or point the agent at the repo). The agent reads `context/kitControlIntrol.txt` (rules and API), `context/llms.txt` (index of the CDL-JSON sources and kitControl primitive examples) and this page.
2. **Describe** the sequence: setpoints, deadbands, equipment count, modes, etc. Specificity improves results.
3. **Iterate**: the agent picks a path, writes the CDL or script, runs it, reads tracebacks and importer findings, and fixes errors until `save()` succeeds.
4. **Download** the `.bog` and import it into Niagara Workbench for review.

Advantages for quick experiments: no local Python setup required in the chat environment, fast iteration in conversation.

## Agent flow (diagram)

```mermaid
flowchart TD
  start([Start chat session]) --> upload[User uploads pybog zip]
  upload --> describe[User describes desired control logic]
  describe --> init[Agent extracts context files and builder]
  init --> iterate{{Is first attempt?}}

  iterate -- Yes --> gen[Agent picks a path and writes CDL or a Python script]
  iterate -- No  --> fix[Agent repairs script using previous code and traceback]

  gen --> write[Write script to sandbox]
  fix --> write

  write --> run[Execute script and build .bog]
  run --> success{Run ok and file created?}

  success -- Yes --> done[Present download link\nExit]
  success -- No  --> cap[Capture error/traceback]
  cap --> retry{Attempts < max allowed?}
  retry -- Yes --> incr[Update attempt count and context]
  incr --> iterate
  retry -- No --> fail[Report failure\nExit]
```

## Tips

- **Be specific** about setpoints, deadbands, and equipment roles.
- **Validate in Workbench** after download; adjust links or priorities as needed.
- Regenerate [LLM context bundles](llm-context.md) if you add examples the agent should see.

For local, reproducible builds, prefer editable install + pytest as in [installation-and-examples.md](installation-and-examples.md).
## Four verdicts every generated archive needs

A green Python run is not a station pass. Treat these as separate results and do not let one stand in for another:

1. **Archive produced** — `save()` and the PyBog validator (`assert_valid_bog` / `inspect_bog_archive`) succeed. Under `policy="commissioning"` the export policy also refuses known offline/deploy differences.
2. **Offline parity** — the case row in `validation/RESULTS.md` (or `unverified` when no peer ran). Bound to the source digests in `validation/results_sources.json`.
3. **Native behavior** — a Niagara station replay of the same inputs. Until that is recorded, mark `native_runtime` **UNTESTED** in the evidence sidecar.
4. **Visual inspection** — open the wire sheet in Workbench and confirm a technician can trace inputs, decisions, stored values and outputs. Mark `visual_inspection` **UNTESTED** until then.

The sidecar `<name>.evidence.json` next to each generated `.bog` holds these verdicts together with the archive's SHA-256. See [validation/README.md](../validation/README.md#evidence-levels).
