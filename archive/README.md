# Archive

Hand-written Python sequences retired in favor of CDL. They are kept for history only.

- Not maintained, not tested, and not run by `run_all_examples.py` or `run_all_playgrounds.py`.
- Not part of the AI context: `generate_llm_docs.py` skips any `archive` directory, and `context/llms*.txt` no longer list them.
- Do not copy them into new work. Author control sequences as CDL-JSON (`examples/cdl_bogs/sources/`) and import them with `bog_builder.cdl.import_cdl_json`; see [docs/CDL_COVERAGE.md](../docs/CDL_COVERAGE.md). The kitControl primitive examples that remain in `examples/` and `playgrounds/` show single blocks.

| Folder | Contents |
| --- | --- |
| `examples/` | 12 hand-built sequences (chiller plants, G36 trim and respond, VAV requests, pump rotation, rate limiting) |
| `playgrounds/` | 4 hand-built sorting/averaging/thermostat sequences |
| `mcp_efforts/` | MCP server and agent experiments (retired; agents use the PyBog Python API and scripts directly) |
| `golden/` | XML snapshots those example scripts produced when they were retired |
