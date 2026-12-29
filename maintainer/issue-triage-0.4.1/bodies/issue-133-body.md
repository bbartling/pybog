### Description

`Flattener.render` in `cdl/flatten.py` accepts only two-part ranges (`a:b`) in an array comprehension. A range with a step, `a:s:b`, raises `Unresolved("unsupported for-loop range ...")`, so the class cannot be flattened. Modelica allows step ranges, including negative steps (`n:-1:1` counts down), and CDL uses them in parameter bindings such as `final k={i for i in n:-1:1}`.

### Steps to reproduce

1. Unzip the attached `issue3-step-range-files.zip` and put `StepRangeRepro` on `MODELICAPATH` next to the Modelica Buildings Library v14.0.0.
2. Convert the package with modelica-json (commit `9f6ec3d`, as pinned in `tools/g36_official/pins.json`):
   `node modelica-json/app.js -i StepRangeRepro -o json -d mj-out`
3. Flatten both classes:
   - `python -m bog_builder.cdl.flatten mj-out/json StepRangeRepro.Forward --defaults -o forward.json`
   - `python -m bog_builder.cdl.flatten mj-out/json StepRangeRepro.Reverse --defaults -o reverse.json`

`Forward` writes its gains as `{n - i + 1 for i in 1:n}`, and `Reverse` writes the same gains as `{i for i in n:-1:1}`. The modelica-json output carries the range as the string `"n:-1:1"`.

### Expected behavior

Both classes flatten to three `Reals.MultiplyByParameter` blocks with `k` = 3, 2, 1.

### Actual behavior

- `Forward` flattens as expected: `gai_1` k=3, `gai_2` k=2, `gai_3` k=1.
- `Reverse` fails: `cannot flatten StepRangeRepro.Reverse: unsupported for-loop range 'n:-1:1'`.

### Suggested fix

Accept three-part ranges (`a:s:b`) in `Flattener.render` alongside `a:b`, and render them as a Python range that includes `b` when it falls on the grid and counts down for a negative step. With this change, `Reverse` flattens to the same gains as `Forward`, and the existing flatten tests pass. See `flatten-step-range.patch` in the attached zip for more info.

### Additional files

`issue3-step-range-files.zip`:
- `StepRangeRepro/`: the package (`Forward.mo`, `Reverse.mo`, `package.mo`, `package.order`). It uses only CDL blocks from MBL v14.0.0.
- `flatten-step-range.patch`: a possible fix. It accepts `a:b` and `a:s:b` and renders `range(a, b + (1 if s > 0 else -1), s)`, which includes `b` when it falls on the grid and counts down for a negative step. With the patch, `Reverse` flattens to the same gains as `Forward`, and `pytest tests -k flatten` passes (29 tests).

### Version and OS

- pybog: develop at `9752caa` (2026-12-14), also seen at `e191bcf`
- modelica-json `9f6ec3d`
- Modelica Buildings Library v14.0.0 (`ad48324b`)
- Python 3.12, Linux

### Additional context

None of the Guideline 36 sequences in `docs/g36-official-sweep.md` hit this. It came up in composite blocks that order a vector from largest to smallest.

[issue3-step-range-files.zip](https://github.com/user-attachments/files/36482831/issue3-step-range-files.zip)


### Triage 2026-12-29
- [ ] Flatten step ranges — in flight [#155](https://github.com/bbartling/pybog/pull/155); check when merged
