# Architecture: typed knowledge graph

The **pybog** project constructs a **typed knowledge graph** of Niagara components. Every component, slot, and connection is represented as a node or edge, and relationships are validated in real time using Pydantic models. Instantiating a component or linking two slots does not merely serialize XML—it reasons over the structure and rejects constructs that violate Niagara typing rules.

At the center is the slot-type ontology (see `type_maps.py`: `SLOT_TYPE_MAPPING`, `COMPONENT_OUTPUT_TYPE`, `CONVERSION_MAP`). It records what each slot expects—`StatusNumeric`, `StatusBoolean`, `RelTime`, `FrozenEnum`, and so on—and lets `BogFolderBuilder` behave as a **compiler**, not a blind assembler.

When you call `builder.add_link()`, the builder:

1. Looks up the expected type of the target slot.
2. Compares it to the source component’s declared output type.
3. If they differ, consults `CONVERSION_MAP`, inserts the appropriate Niagara converter block, and rewires the edge.

That automatic mediation reduces `ClassCastException`-style problems in Workbench and keeps large graphs type-consistent.

The resulting graph is **structural** (topology of components and links) and **semantic** (every edge validated against slot types and conversion rules).

See also: [API reference](api-reference.md), [builder tutorial](builder-tutorial.md).