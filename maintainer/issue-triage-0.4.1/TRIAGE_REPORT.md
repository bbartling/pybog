# PyBog open-issue triage (pre–0.4.1)

**Base:** `develop` @ `3f96d73` (includes [#151](https://github.com/bbartling/pybog/pull/151), [#152](https://github.com/bbartling/pybog/pull/152)).

**Apply on GitHub:** Cloud Agent token cannot write issues (`403`). Run as **bbartling**:

```bash
./maintainer/issue-triage-0.4.1/apply_triage.sh
```

After [#153](https://github.com/bbartling/pybog/pull/153)–[#159](https://github.com/bbartling/pybog/pull/159) merge (stack order: 153→159), uncomment the `gh issue close` lines in that script for #124/#125/#133 (or close manually).

## Issue | action | reason

| Issue | Action | Reason |
|------:|--------|--------|
| **#78** | Close as superseded | 0.3.0 roadmap replaced by #135 + children; station/PID → #127, replay → #126 |
| **#80** | Label `deferred`, keep open | Python emitter is optional output target, not verified Modelica-first pipeline |
| **#117** | Label `deferred`, keep open | WASM target is out-of-band until a Niagara-relevant profile exists |
| **#124** | Comment; close after #153 | Workbench massive batch false-green fixed in [#153](https://github.com/bbartling/pybog/pull/153) |
| **#125** | Comment; close after #154 | Timer `.y` vs bare input fixed in [#154](https://github.com/bbartling/pybog/pull/154) |
| **#126** | Comment + body footer | Direct CXF corpus/replay drift; #78 §9 migrated |
| **#127** | Comment + body footer | Coverage ledger; #78 §2–3 station/PID tasks migrated |
| **#133** | Comment; close after #155 | `a:s:b` flatten ranges in [#155](https://github.com/bbartling/pybog/pull/155) |
| **#135** | Comment + checklist edit | Parent; links #136–#140 evidence (0.4.0 + #151/#152 partial) |
| **#136** | Comment + checklist edit | GHCR lock shipped 0.4.0; Standard 231 profile + negatives remain |
| **#137** | Comment + checklist edit | doctor/bootstrap/build shipped; wheel-outside-checkout CI remains |
| **#138** | Comment + checklist edit | Engineering pipeline + `--delivery` [#152]; negative fixture catalog open |
| **#139** | Comment + checklist edit | Trace columns [#151], delivery gates [#152]; **Niagara equivalence stays open** |
| **#140** | Comment + checklist edit | Agent docs Modelica-first; full NL walkthrough + extensions open |

## Fix PR map (engineering review)

| PR | Merged | Issue(s) |
|----|--------|----------|
| [#151](https://github.com/bbartling/pybog/pull/151) | Yes | #139 (trace columns) |
| [#152](https://github.com/bbartling/pybog/pull/152) | Yes | #138, #139, #140 (`--delivery`) |
| [#153](https://github.com/bbartling/pybog/pull/153) | Open (CI green) | #124 |
| [#154](https://github.com/bbartling/pybog/pull/154) | Open (CI green) | #125 |
| [#155](https://github.com/bbartling/pybog/pull/155) | Open (CI green) | #133 |
| [#156](https://github.com/bbartling/pybog/pull/156) | Open (CI pending) | #140 (fidelity summary / effective params) |
| [#157](https://github.com/bbartling/pybog/pull/157) | Open (CI pending) | #126 (bench ref cache) |
| [#158](https://github.com/bbartling/pybog/pull/158) | Open (CI pending) | #136 (toolchain manifest / `image_reference`) |
| [#159](https://github.com/bbartling/pybog/pull/159) | Open (CI near green) | #139 (typed per-output requirements) |