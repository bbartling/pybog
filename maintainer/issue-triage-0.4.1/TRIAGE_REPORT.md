# PyBog issue triage (pre–0.4.1) — owner runbook

**Do not merge this folder into `develop`.** Use this document only; run `gh` as **bbartling**.

**Engineering-review PRs (final numbering, 2026-12-29):**

| PR | Status | Closes / narrows |
|----|--------|------------------|
| [#151](https://github.com/bbartling/pybog/pull/151) | **Merged** | #139 trace columns |
| [#152](https://github.com/bbartling/pybog/pull/152) | **Merged** | #138/#139/#140 `--delivery` |
| [#153](https://github.com/bbartling/pybog/pull/153) | **Merged** | #124 Workbench batch |
| [#154](https://github.com/bbartling/pybog/pull/154) | **Merged** | #125 Timer `.y` |
| [#155](https://github.com/bbartling/pybog/pull/155) | **Merged** | #133 flatten `a:s:b` |
| [#157](https://github.com/bbartling/pybog/pull/157) | **Merged** | #126 bench cache |
| [#158](https://github.com/bbartling/pybog/pull/158) | **Merged** | #136 host `pybog-toolchain.json` |
| [#156](https://github.com/bbartling/pybog/pull/156) | **Open** | #140 fidelity summary / effective params |
| [#159](https://github.com/bbartling/pybog/pull/159) | **Open** | #139 typed requirements |
| [#162](https://github.com/bbartling/pybog/pull/162) | **Open** | Release **0.4.1** (changelog + pins; digest follow-up after merge) |

**`develop` tip after #158:** `2888608a6179048b4d8663f977324f6c7cd571c4` (`Read release manifest for host toolchain image`).

**Release branch head (0.4.1):** `b74e668` on `cursor/release-0.4.1-d17b` — confirm green CI on [#162](https://github.com/bbartling/pybog/pull/162) before merge.

## Issue | action | reason

| Issue | Action | Reason |
|------:|--------|--------|
| **#78** | `gh issue close 78 --reason "not planned"` + comment: superseded by #135/#127/#126 | 0.3.0 roadmap |
| **#80** | `gh label create deferred` (if needed), `gh issue edit 80 --add-label deferred` | Python emitter deferred |
| **#117** | same `deferred` label | WASM deferred |
| **#124** | Close with link to **#153** | Workbench batch |
| **#125** | Close with link to **#154** | Timer normalization |
| **#133** | Close with link to **#155** | Flatten step ranges |
| **#126** | Comment: replay/CXF scope; link **#157** | Corpus + cache |
| **#127** | Comment: station/PID tasks migrated from #78 | Coverage ledger |
| **#135** | Comment + edit checklist (#136–#140 evidence) | Parent |
| **#136–#140** | Comment + check items landed via #151–#159 | Architecture children |
| **#139** | **Keep open** — Niagara station equivalence | Licensed bench |

### #78 close comment (paste)

```
Superseded after 0.4.0 engineering review. Station/PID → #127. Replay/CXF → #126. Pipeline → #135 (#136–#140). Merged on develop: #151–#155, #157, #158. Still open: #156, #159.
```

### Post–0.4.1 merge (optional if #156/#159 land later)

```bash
gh issue close 125 --comment "Fixed by https://github.com/bbartling/pybog/pull/154"
gh issue close 133 --comment "Fixed by https://github.com/bbartling/pybog/pull/155"
```

(#124 close with #153 if not already done.)