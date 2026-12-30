---
title: Logical.Edge
parent: kitControl block reference
nav_exclude: true
---

# Logical.Edge

LBNL Buildings v14.0.0 reference: [Logical.Edge](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Logical_Edge.html).

Fidelity: approximate.

Rising edge on stock OneShot; offline it is a one-step pulse (CDL edge()).

## Niagara lowering

Stock kitControl types: OneShot.

Example archive: `examples/cdl_bogs/elementary/logical_edge.bog`.

LBNL replay cases: lbnl.logical.edge.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Logical;
model PyBogDocs_Logical_Edge "Minimal snippet for docs"
  Edge inst(u1=0);
end PyBogDocs_Logical_Edge;
```
