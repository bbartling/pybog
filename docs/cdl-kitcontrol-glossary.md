# CDL ↔ kitControl glossary (for humans)

Coding agents should use the words below when talking to technicians. PyBog keeps internal names such as `offline_only`, `Fidelity.simulation_only`, and the coverage table kind **offline only** so APIs and tests stay stable.

Do **not** use “offline” alone when you mean a CDL block class. A controls tech often calls a **Niagara station that is not on a live BAS network** “offline” (for example a laptop or soft station in Workbench). That is unrelated to the mapping kinds below.

## Mapping kinds (CDL elementary block → Niagara)

| Term (use with humans) | Meaning |
| --- | --- |
| **Exact** | Stock `kitControl` blocks implement the CDL block with no documented behavioral gap for pybog’s lowering. |
| **Approximate** | Stock `kitControl` blocks stand in for the CDL block; timing, filtering, hysteresis, or initialization may differ on a **Niagara station**. See [export-policy.md](export-policy.md) and the wire-sheet **DevNote** for which differences block a `commissioning` export. |
| **Simulation-only** | Valid ASHRAE CDL that runs in **OpenModelica** and **pybog’s Python CDL simulator**, but has **no** equivalent stock `kitControl` block. Logic will **not** behave as designed on **any** Niagara station—soft station, laptop Workbench, or JACE. In code and [kitcontrol-coverage.md](kitcontrol-coverage.md) this tier is often labeled **offline only**. |
| **Not mapped** | The importer cannot lower the class; it stops with an error naming the class. |

## Validation and “station” words

| Term | Meaning |
| --- | --- |
| **Headless / archive validation** | `pybog build` gates, `pybog validate`, BogCheck decode under `nre`. Confirms the `.bog` structure and export policy; **not** proof the logic runs correctly on a station. |
| **Bench station** | A **throwaway** Niagara station the human names for testing (see [station-parse-check.md](station-parse-check.md)). Not production equipment. |
| **Live station** | Production or site equipment on a real BAS network. PyBog never auto-starts or auto-saves here. |
| **Station parse check** | Human-driven import/save on a bench station; looks for link-activation failures. Optional and conversation-only. |

## Recovering fidelity when revising an existing `.bog`

Before suggesting edits, tell the human which blocks are **approximate** or **simulation-only**:

1. **DevNote on the wiresheet** — every CDL import adds a `DevNote` text block (`b:WsTextBlock`) listing mappings and stand-ins.
2. **Re-import for diagnostics** — from the same CXF or CDL-JSON source, run `pybog convert` (or `import_cdl_json(..., policy="exploratory")`) and read `builder.export_diagnostics`, or use `pybog build` and read the end-of-build fidelity summary.
3. **Commissioning refusal** — `policy="commissioning"` lists blocking findings; non-blocking approximations remain on `export_diagnostics`.

See [kitcontrol-coverage.md](kitcontrol-coverage.md) when **choosing** CDL blocks for a deployable wiresheet.