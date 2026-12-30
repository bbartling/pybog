# Documentation audit (Phase 1) — GH Pages prep

**Scope:** Every Markdown file outside `research/`, all links therein, CLI references vs `pybog --help` (2026-12-30 on `develop`), package version vs **0.4.1** (`pyproject.toml`).

**Out of scope:** `research/**` content (including `research/ai-modelica-bench/README.md` and `round2/REPORT.md`, owned by [PR #167](https://github.com/bbartling/pybog/pull/167)). The published site should link only to [`research/ai-modelica-bench/round2/REPORT.md`](../research/ai-modelica-bench/round2/REPORT.md).

**Parallel cleanup PR:** Not open on `develop` as of this audit (tree still contains `archive/`, `pilot/`, round-1 bench paths). Rows below flag what that PR is expected to remove; **re-run this script after merge** before Phase 2 site build.

**Link HTTP check:** 34 unique external URLs in scope — all returned OK (HEAD/GET). No broken internal relative links.

**CLI:** Documented `pybog` subcommands match shipping CLI: `convert`, `doctor`, `bootstrap`, `check`, `simulate`, `build`, `validate`, `report`, `generate-test-pack`. Maintainer-only `python -m bog_builder.*` paths in `docs/making-cdl.md`, `docs/CXF.md`, and `docs/analyzer.md` are valid modules (not end-user CLI).

**Phase 2 writing rules (owner):** Plain prose, minimal bold, purposeful links only — at most one link per table cell. No link bars (` · `), no multi-link table cells like round-1 bench reports.

---

## Summary

| Category | Count |
|----------|------:|
| Markdown files scanned (excl. `research/`) | 56 |
| Files to delete or drop after cleanup merge | 3 (`archive/README.md`, `pilot/*`) + round-1 bench tree (research, not edited here) |
| Docs over 800 words needing split/merge for site | 9 |
| Docs with heavy bold / link clutter | 12 |
| Overlapping kitControl / coverage docs to consolidate | 4 |
| References to `archive/` to remove after cleanup | 5 files |

---

## Findings table

| File | Problem | Recommendation |
|------|---------|----------------|
| `README.md` | Dense ` · ` link bars; 2 lines with 4+ links each | **replace with short prose + one docs site link** |
| `README.md` | Points at `research/ai-modelica-bench/README.md` (round 1 landing) | **fix** — site links only `round2/REPORT.md` |
| `archive/README.md` | Parallel cleanup removes `archive/` | **delete** |
| `pilot/README.md` | Parallel cleanup removes pilot bundles | **delete** |
| `pilot/RELEASE-0.4.0.md` | Stale 0.4.0 release copy + zip links | **delete** |
| `pilot/RELEASE-0.4.0.md` | `pip install pybog==0.4.0` | **delete** (file removed with pilot) |
| `docs/bench-pilot.md` | Exhaust-fan-centric bench pack; overlaps `station-parse-check` / toolchain | **merge** into GH Pages “Build & verification” (short) after pilot zip removal |
| `docs/CDL_COVERAGE.md` | Overlaps generated `kitcontrol-coverage.md` | **merge** into kitControl reference index; **delete** standalone page |
| `docs/kitcontrol-components.md` | Niagara palette checklist; overlaps coverage table | **delete** after block reference pages exist |
| `docs/approximate-65.md` | Tracker duplicates coverage “65-class” notes; cites 0.3.0 | **merge** into export-policy or generated block pages; **delete** or archive |
| `docs/modelica-first-checklist.md` | Pre-0.4.0 release checklist; pins “0.3.1” narrative | **delete** or fold 3 bullets into changelog |
| `docs/CXF.md` | 1407 words | **split or merge** into “CXF input” site section (~500 words) |
| `docs/ai-agent-workflow.md` | 1432 words; heavy bold (~22/500 words) | **split or merge** “Writing CDL with an agent” |
| `docs/export-policy.md` | 1670 words | **split** (policy vs commissioning findings glossary) |
| `docs/g36-official-sweep.md` | 2706 words; maintainer-facing | **merge** into toolchain/maintainer appendix or **exclude** from public nav |
| `docs/headless-validation.md` | 1153 words; heavy bold | **split** BogCheck vs ingest under “Build & verification” |
| `docs/making-cdl.md` | 1122 words | **split** user path vs flatten maintainer detail |
| `docs/station-parse-check.md` | 1303 words; very heavy bold (~49/500 words) | **rewrite** as short ladder + link to `examples/station_checks/` |
| `docs/kitcontrol-coverage.md` | 4796 words; huge linked table | **replace** with script-generated per-class pages; keep one index |
| `docs/kitcontrol-coverage.md` | References `playgrounds/` | **verify** after cleanup (may remove stale playgrounds) |
| `docs/installation-and-examples.md` | Link-list line; references `archive/` and `playgrounds/` | **fix** prose; drop archive pointer |
| `docs/llm-context.md` | Link clutter + bold; references `archive/` | **merge** into agent workflow or **delete** from site nav |
| `docs/ai-agent-workflow.md` | References `archive/` | **delete ref** |
| `docs/approximate-65.md` | References 0.3.0; references `archive/` | **merge/delete** |
| `CHANGELOG.md` | Narrative references removed `archive/` | **fix** wording only (history OK) |
| `docs/ROADMAP.md` | Table cell with multiple links; heavy bold | **fix in Phase 2** or drop from site nav |
| `docs/cdl-kitcontrol-glossary.md` | Heavy bold (~63/500 words) | **trim** for site; keep definitions |
| `docs/architecture.md` | Heavy bold | **trim** |
| `docs/graph-traversal.md` | Heavy bold; niche API | **exclude** from main nav or one short page |
| `docs/disclaimer.md` | Heavy bold | **trim** |
| `examples/station_checks/README.md` | 2556 words; station lab notebook | **keep in repo**; site gets one paragraph + link |
| `validation/README.md` | 1214 words; maintainer harness | **exclude** from main nav or “Maintainers” stub |

### Link & typography clutter (Phase 2 must fix)

| File | Problem | Recommendation |
|------|---------|----------------|
| `docs/station-parse-check.md` | ~128 `**` pairs in tables/steps | **trim bold** — use headings instead |
| `docs/headless-validation.md` | ~66 `**` pairs | **trim bold** |
| `docs/ai-agent-workflow.md` | ~62 `**` pairs | **trim bold** |
| `docs/cdl-kitcontrol-glossary.md` | ~54 `**` pairs | **trim bold** |
| `docs/llm-context.md` | 4+ links on one line | **collapse to prose + one link** |

*(Do not restyle `research/ai-modelica-bench/round2/REPORT.md` — table link density is intentional there; site only links out to it.)*

---

## Duplicated content (consolidate for GH Pages)

| Topic | Current files | Recommendation |
|-------|----------------|----------------|
| CDL → kitControl mapping | `kitcontrol-coverage.md`, `CDL_COVERAGE.md`, `approximate-65.md`, `cdl-kitcontrol-glossary.md` | **One generated reference** + short glossary page |
| Niagara palette inventory | `kitcontrol-components.md` | **delete** (vendor doc is source of truth) |
| Agent onboarding | `ai-agent-workflow.md`, `agent-build.md`, `llm-context.md`, `AGENTS.md` | **Site:** workflow + build handoff; **repo:** keep `AGENTS.md` for agents |
| Install / toolchain | `installation-and-examples.md`, `toolchain.md`, README “Try PyBog” | **One “Getting started”** page |
| Validation | `station-parse-check.md`, `headless-validation.md`, `bench-pilot.md`, `export-policy.md` | **One “Build & verification”** section with subpages |

---

## GH Pages nav (Phase 2, after cleanup merge)

Match [open-fdd `docs-pages.yml`](https://github.com/bbartling/open-fdd/blob/master/.github/workflows/docs-pages.yml) pattern (MkDocs or equivalent — to be chosen in Phase 2).

| Nav item | Source material |
|----------|-----------------|
| Getting started | Trimmed README + `installation-and-examples.md` + `toolchain.md` |
| Writing CDL with an agent | `making-cdl.md` + `ai-agent-workflow.md` + `agent-build.md` |
| CXF input | Trimmed `CXF.md` (post-cleanup) |
| Build & verification | `export-policy.md` + `station-parse-check.md` + `headless-validation.md` |
| Toolchain | `toolchain.md` + `toolchain/windows` pointers |
| kitControl block reference | Generated from mapping table + `kitcontrol-coverage.md` |
| AI benchmark | Single page → `research/ai-modelica-bench/round2/REPORT.md` only |
| Changelog | `CHANGELOG.md` (excerpt or include) |

---

## Regenerating this audit

```bash
python3 tools/doc_audit_phase1.py              # table + heuristics
python3 tools/doc_audit_phase1.py --check-external   # also HTTP-check external URLs
```

Phase 2 starts **after** the archive/pilot/bench round-1 cleanup PR merges into `develop`, then rebase the site branch.