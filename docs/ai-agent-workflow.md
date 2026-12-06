# Conversational agent workflow

You can prototype wire sheets by uploading this repository to a coding agent (e.g. ChatGPT Agent mode), describing the control sequence in natural language, and iterating until a valid `.bog` is produced.

![Agent mode in ChatGPT](https://raw.githubusercontent.com/bbartling/pybog/develop/snips/agent_mode_snip.png)

## Typical flow

1. **Upload** a zip of the project (or point the agent at the repo). The agent reads `context/llms.txt` (CDL-JSON sources and kitControl primitive examples) and the builder API. New sequences should be written as CDL-JSON and imported with `bog_builder.cdl.import_cdl_json`; do not copy anything from `archive/`.
2. **Describe** the sequence â€” setpoints, deadbands, equipment count, modes, etc. Specificity improves results.
3. **Iterate** â€” the agent writes a script using `BogFolderBuilder`, runs it, reads tracebacks, and fixes errors until `save()` succeeds.
4. **Download** the `.bog` and import it into Niagara Workbench for review.

Advantages for quick experiments: no local Python setup required in the chat environment, fast iteration in conversation.

## Agent flow (diagram)

```mermaid
flowchart TD
  start([Start chat session]) --> upload[User uploads pybog zip]
  upload --> describe[User describes desired control logic]
  describe --> init[Agent extracts context files and builder]
  init --> iterate{{Is first attempt?}}

  iterate -- Yes --> gen[Agent generates Python script]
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
