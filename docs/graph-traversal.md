# Traversing Baja Object Graphs

Niagara represents a station as a directed graph of objects and properties. The XML inside `.bog` and `.dist` archives is that graph serialized.

The graph is **not strictly hierarchical**: links can cross folders, and cycles may appear in complex projects.

## Practices

- **Parse once, traverse many.** Load `file.xml` into `xml.etree.ElementTree` and keep the root; avoid repeated parsing.
- **BFS/DFS with a visited set.** Components have handles (`h` attribute); track visited handles to avoid loops.
- **Follow containment and links.** Nesting uses `<p h=...>`; logical wiring uses `b:Link` children.
- **Handle → name map.** Link `sourceOrd` values like `h:123` need a dictionary to resolve targets.
- **Palettes.** The `t` attribute encodes palette and type (e.g. `kitControl:Add`); group by palette for statistics.

## Status

Graph utilities in pybog are still evolving; deeper graph-theory helpers and performance work remain open. For production inspection today, use the [analyzer](analyzer.md) module.

See also: [architecture.md](architecture.md).