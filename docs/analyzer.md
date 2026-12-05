# Analyzer and comparator

The `bog_builder.analyzer` module parses `.bog` and `.dist` archives and exposes structured views of components, properties, and links.

## Analyzer

It:

- Extracts a **flat JSON structure** of components, properties, and links.
- Builds a **handle map** for resolving `h:` references.
- Counts **kitControl** block types and can render bar/pie charts.

### Example

```bash
python -m bog_builder.analyzer analyze "/path/to/file.dist" \
  -o "/path/to/output.json" \
  --plots "/path/to/plots"
```

Produces:

- `output.json` — machine-readable analysis.
- `kitcontrol_counts_bar.png` and `kitcontrol_counts_pie.png` in the plots directory.

![kitControl bar chart](https://raw.githubusercontent.com/bbartling/pybog/develop/snips/kitcontrol_counts_bar.png)

![kitControl pie chart](https://raw.githubusercontent.com/bbartling/pybog/develop/snips/kitcontrol_counts_pie.png)

## BogComparator

`BogComparator` diffs two `.bog` or `.dist` files:

- Components added, removed, or modified.
- Property and link changes, including converter insertions.

```bash
python -m bog_builder.analyzer compare /path/to/version_A.bog /path/to/version_B.bog
```

The report uses `+` / `-` markers for adds/removes and lists field-level changes for modified components.

See also: [graph-traversal.md](graph-traversal.md).