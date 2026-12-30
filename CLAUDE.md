# Claude / coding-agent entry point

Read **`AGENTS.md`** first, then **`docs/station-parse-check.md`** whenever you generate or change `.bog` files.

**Default:** Modelica CDL + `pybog build` first; on revisions stay in CDL. Propose hand-wired Python only as a last resort after repeated CDL tries (or impossible CDL), with tradeoffs stated—proceed only if the human agrees.

- API and CDL workflow: `context/kitControlIntrol.txt`, `docs/ai-agent-workflow.md`
- Validation ladder + optional live station check (human only): `docs/station-parse-check.md`
- BogCheck / decode-only: `https://bbartling.github.io/pybog/build-verification.html`