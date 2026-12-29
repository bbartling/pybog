**Parent checklist (evidence children)**

| Child | Status on `develop` (3f96d73) |
|-------|-------------------------------|
| #136 Toolchain lock / GHCR | **Largely shipped** in 0.4.0 (`pybog-toolchain.json`, `toolchain.yml`, pinned digest) — remaining: extra profiles, ARM64 doc, negative CI matrix |
| #137 PyPI bootstrap | **Largely shipped** (`pybog doctor`, `bootstrap`, container `build`) — remaining: wheel-outside-checkout smoke in CI |
| #138 Verified front end | **Partial** — engineering pipeline + `--delivery` [#152](https://github.com/bbartling/pybog/pull/152); negative fixture catalog still open |
| #139 Verification | **Partial** — independent requirements + trace columns [#151](https://github.com/bbartling/pybog/pull/151); **Niagara bench equivalence still open** (licensed disposable station) |
| #140 Agent workflow | **Partial** — `AGENTS.md` / agent docs Modelica-first; extension qualification + full NL walkthrough still open |

Open fix PRs before 0.4.1: [#153](https://github.com/bbartling/pybog/pull/153) (#124), [#154](https://github.com/bbartling/pybog/pull/154) (#125), [#155](https://github.com/bbartling/pybog/pull/155) (#133).

Issue body checklist updated in this triage pass (see `maintainer/issue-triage-0.4.1/bodies/issue-135-body.md`).