# LLM context bundles

The `context/` directory holds documentation formatted for LLM agents.

**CDL first.** Author control sequences as CDL-JSON and import them with `bog_builder.cdl.import_cdl_json`; see [CDL_COVERAGE.md](CDL_COVERAGE.md) and [export-policy.md](export-policy.md). The Python scripts left in `examples/` and `playgrounds/` show single kitControl primitives (PID, schedules, lead/lag, linear reset, math). Retired hand-written sequences live in [`archive/`](../archive/README.md) and are deliberately left out of the bundle. Agents use the PyBog Python API and command-line scripts directly; the old MCP server experiments are archived in `archive/mcp_efforts/` and are not part of the bundle.

Outputs:

- **`llms.txt`** — index listing each bundled file and its directory: the primitive example scripts, the CDL example generators, and every CDL-JSON source under `examples/cdl_bogs/sources/`.
- **`llms-full.txt`** — full text of every bundled file with delimiters (`=== FILE: ... ===`, `=== CODE START ===`, `=== CODE END ===`). Can be large (tens of thousands of tokens).

Generate (any directory named `archive` is skipped):

```bash
python src/bog_builder/generate_llm_docs.py --examples examples --output context
```

Use `llms.txt` for a quick index or `llms-full.txt` when the agent needs complete sources. `context/kitControlIntrol.txt` is a hand-written kitControl primer.
