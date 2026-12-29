# PyBog issue triage (pre–0.4.1) — owner runbook

**Do not merge this folder into `develop`.** Use this document only; run `gh` as **bbartling**.

**Engineering-review and release PRs (final, 2026-12-29):**

| PR | Status | Closes / narrows |
|----|--------|------------------|
| [#151](https://github.com/bbartling/pybog/pull/151) | **Merged** | #139 trace columns |
| [#152](https://github.com/bbartling/pybog/pull/152) | **Merged** | #138/#139/#140 `--delivery` |
| [#153](https://github.com/bbartling/pybog/pull/153) | **Merged** | #124 Workbench batch |
| [#154](https://github.com/bbartling/pybog/pull/154) | **Merged** | #125 Timer `.y` |
| [#155](https://github.com/bbartling/pybog/pull/155) | **Merged** | #133 flatten `a:s:b` |
| [#156](https://github.com/bbartling/pybog/pull/156) | **Merged** | #140 fidelity + #139 typed reqs (squash) |
| [#157](https://github.com/bbartling/pybog/pull/157) | **Merged** | #126 bench cache |
| [#158](https://github.com/bbartling/pybog/pull/158) | **Merged** | #136 host `pybog-toolchain.json` |
| [#159](https://github.com/bbartling/pybog/pull/159) | **Closed** (duplicate of #156 squash) | #139 typed requirements |
| [#161](https://github.com/bbartling/pybog/pull/161) | **Merged** | AI bench Round 2 (research) |
| [#162](https://github.com/bbartling/pybog/pull/162) | **Merged** | Release **0.4.1** on `develop` (`2030f30`) |
| [#166](https://github.com/bbartling/pybog/pull/166) | **Open** | GHCR digest pin for 0.4.1 (after Toolchain) |

**`develop` after #162:** `2030f30876bd007085daef344b1c2776a104f67a`.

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
Superseded after 0.4.0 engineering review. Station/PID → #127. Replay/CXF → #126. Pipeline → #135 (#136–#140). Shipped in 0.4.1: #151–#158, #156; #159 closed as duplicate of #156.
```

### Post–0.4.1

```bash
gh issue close 125 --comment "Fixed by https://github.com/bbartling/pybog/pull/154"
gh issue close 133 --comment "Fixed by https://github.com/bbartling/pybog/pull/155"
```

(#124 close with #153 if not already done.)