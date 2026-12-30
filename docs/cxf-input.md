---
title: CXF input
nav_order: 4
---

# CXF input

CXF is the JSON-LD output from modelica-json (`-o cxf`). Use it when you already have flattened CXF on disk instead of a single `.mo` file.

```bash
pybog convert path/to/Sequence.jsonld -o sequence.bog --policy commissioning
```

`--cxf-dir` points at the directory that holds dependent class files. `--param NAME=VALUE` overrides CXF parameters. Commissioning policy refuses sequences whose archives are known to differ from the CDL; see Build and verification.

CDL-JSON under `examples/cdl_bogs/sources/` is also accepted:

```bash
pybog convert examples/cdl_bogs/sources/elementary/reals_greater.json -o reals_greater.bog
```

Composite G36 sequences with arrays or unevaluated conditions may need flattening first (`python -m bog_builder.cdl.flatten` on modelica-json JSON output). Flatten provenance with dropped asserts or placeholders blocks commissioning export until resolved.

The default engineering path remains Modelica CDL plus `pybog build`, which runs syntax check, `translateModel`, CDL validation, optional requirements, and CXF export in one pipeline.