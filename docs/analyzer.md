# Analyzer and comparator

`bog_builder.analyzer` reads a `.bog` or `.dist` archive (or a bare `file.xml`) and reports its structure, or diffs two of them. It works on the archive alone and needs no Niagara install.

## Analyze one archive

```bash
python -m bog_builder.analyzer analyze path/to/file.bog --format json
```

`--format` is `table` (default), `json` or `md`. `--ignore-ws-annotations` leaves wire-sheet layout nodes out of the index. The report holds:

| Field | Meaning |
| --- | --- |
| `node_count` | every `<p>` node in the graph: components and their properties |
| `link_count` | `b:Link` and `b:ConversionLink` data links |
| `missing_handles` | components directly under a folder that have no `h` handle, so no link can name them as a source |
| `duplicate_handles` | handles used by more than one node |
| `unresolved_link_sources` | link sources (`h:<handle>.<slot>`) whose handle no node carries |
| `suggestions` | folders with no wire-sheet annotation of their own |

## Compare two archives

```bash
python -m bog_builder.analyzer compare version_a.bog version_b.bog --ignore all --format md
```

`--format` is `table` (default), `json`, `md` or `html`. `--ignore` is `handles` (default), `ws-annotations`, `all` or `none`. With handles ignored, a link is compared by the path of its source component, so two builds that number their handles differently compare equal.

The report lists nodes that were added, removed or modified. A modified component shows its attributes on each side and its incoming links as `(source path.slot, target path.slot)` pairs.

From Python:

```python
from pathlib import Path
from bog_builder.analyzer import CompareOptions, build_index, compare, diagnose

report = diagnose(build_index(Path("file.bog"), ignore_ws_annotations=False))
diff = compare(Path("a.bog"), Path("b.bog"), CompareOptions(ignore_handles=True))
```

See also: [graph-traversal.md](graph-traversal.md).
