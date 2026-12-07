# LLM context bundles

The `context/` directory holds documentation formatted for LLM agents.

**Agent rules.** See **[`AGENTS.md`](../AGENTS.md)** (handles, links, kitControl slots). **After generating `.bog` files:** **[`station-parse-check.md`](station-parse-check.md)** (validation ladder + optional live station check, human-only). BogCheck decode: [headless-validation.md](headless-validation.md). Also: [`CLAUDE.md`](../CLAUDE.md), [`.cursor/rules/pybog-validation.mdc`](../.cursor/rules/pybog-validation.mdc).

**CDL first.** The bundle teaches three paths, in order: (a) import an official CDL sequence when one fits, (b) write new CDL for anything non-trivial and import it with `bog_builder.cdl.import_cdl_json`, (c) plain Python only for simple glue. Every generated sheet carries a TextBlock developer note (`set_text_note` / `append_text_note`), and the logic has to fit stock kitControl blocks. The rules live in `context/kitControlIntrol.txt` and [ai-agent-workflow.md](ai-agent-workflow.md), which includes a worked example from a plain-English request to CDL to a `.bog`. See also [CDL_COVERAGE.md](CDL_COVERAGE.md) and [export-policy.md](export-policy.md).

The bundle is an allowlist: the Python scripts directly in `examples/` and `examples/cdl_bogs/` (single kitControl primitives such as PID, schedules, lead/lag, linear reset and math, plus the ping-pong and top-five-of-fifteen examples and the CDL tools), the elementary CDL-JSON sources in full, and the official Guideline 36 sources under `examples/cdl_bogs/sources/official/` by name only (they are large; an agent imports the file). The small importer test fixtures in `sources/importer_fixtures/` are left out. Retired hand-written sequences live in [`archive/`](../archive/README.md) and are never bundled. Agents use the PyBog Python API and command-line scripts directly; the old MCP server experiments are archived in `archive/mcp_efforts/` and are not part of the bundle.

Outputs:

- **`llms.txt`** — index listing each bundled file and its directory: the primitive example scripts, the CDL example generators, and every CDL-JSON source under `examples/cdl_bogs/sources/`.
- **`llms-full.txt`** — full text of every bundled file with delimiters (`=== FILE: ... ===`, `=== CODE START ===`, `=== CODE END ===`). Can be large (tens of thousands of tokens).

Generate (any directory named `archive` is skipped, and both files start with a short rules header):

```bash
python src/bog_builder/generate_llm_docs.py --examples examples --output context
```

Use `llms.txt` for a quick index or `llms-full.txt` when the agent needs complete sources. `context/kitControlIntrol.txt` is a hand-written kitControl primer.
