# LLM context bundles

The `context/` directory can hold documentation formatted for LLM agents. A generator concatenates all Python files under `examples/` into agent-friendly text (see [FastMCP LLM-friendly docs](https://gofastmcp.com/getting-started/welcome#llm-friendly-docs) for the general idea).

Outputs:

- **`llms.txt`** — lightweight index listing each example file and path.
- **`llms-full.txt`** — full source of every example with delimiters (`=== FILE: ... ===`, `=== CODE START ===`, `=== CODE END ===`). Can be large (tens of thousands of tokens).

Generate:

```bash
python src/bog_builder/generate_llm_docs.py --examples examples --output context
```

Use `llms.txt` for a quick index or `llms-full.txt` when the agent needs complete example sources.