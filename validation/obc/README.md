# obc CXF graph normalizer (CI only)

Read-only use of [normalframework/obc](https://github.com/normalframework/obc) at the commit in
`validation/pins.json`. This folder is **not** a fork of obc; it imports obc’s `src/parser.ts` at runtime.

## Why a separate `package.json`

obc’s root `npm install` pulls private `@buf/normalframework_*` packages. The parity harness only needs
the parser stack (`parser.ts`, `graph.ts`, `types.ts`), which depends on public `@dagrejs/graphlib` and
`cli-color`. CI installs this folder’s dependencies and symlinks `node_modules` into the obc checkout.

## Usage

```bash
export OBC_ROOT=/path/to/obc   # pinned commit
cd validation/obc && npm ci
ln -sfn "$(pwd)/node_modules" "$OBC_ROOT/node_modules"
npx tsx normalize_cxf_graph.mts --input "$OBC_ROOT/cxf/.../Add.jsonld"
```

PyBog compares this output to `bog_builder.cdl.cxf_graph.cxf_jsonld_to_graph` via
`python -m validation.harness.cxf_parity_run`.