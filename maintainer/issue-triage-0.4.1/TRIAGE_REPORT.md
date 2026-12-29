# PyBog issue triage (pre–0.4.1) — owner runbook

**Do not merge this folder into `develop`.** Use this document only; run `gh` as **bbartling**.

**Engineering-review PRs (final numbering):**

| PR | Status | Closes / narrows |
|----|--------|------------------|
| [#151](https://github.com/bbartling/pybog/pull/151) | Merged | #139 trace columns |
| [#152](https://github.com/bbartling/pybog/pull/152) | Merged | #138/#139/#140 `--delivery` |
| [#153](https://github.com/bbartling/pybog/pull/153) | Merged | #124 Workbench batch |
| [#156](https://github.com/bbartling/pybog/pull/156) | Merged (owner) | #140 fidelity summary / effective params |
| [#159](https://github.com/bbartling/pybog/pull/159) | Merged (owner) | #139 typed requirements |
| [#154](https://github.com/bbartling/pybog/pull/154) | Merge after rebase | #125 Timer `.y` |
| [#155](https://github.com/bbartling/pybog/pull/155) | Merge after rebase | #133 flatten `a:s:b` |
| [#157](https://github.com/bbartling/pybog/pull/157) | Merge after rebase | #126 bench cache |
| [#158](https://github.com/bbartling/pybog/pull/158) | Merge after rebase | #136 host `pybog-toolchain.json` |

**Head SHAs to merge (rebased 2026-12-29):** see agent report for current `gh pr view` — branch tips: `#154` `cb777f3`, `#155` `0248610`, `#157` `6af4d15`, `#158` `b020069`.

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
Superseded after 0.4.0 engineering review. Station/PID → #127. Replay/CXF → #126. Pipeline → #135 (#136–#140). Merged: #151, #152, #153, #156, #159.
```

### After #154–#158 merge

```bash
gh issue close 125 --comment "Fixed by https://github.com/bbartling/pybog/pull/154"
gh issue close 133 --comment "Fixed by https://github.com/bbartling/pybog/pull/155"
```

(#124 close with #153 if not already done.)