---
title: Logical.FallingEdge
parent: kitControl block reference
nav_exclude: true
---

# Logical.FallingEdge

LBNL Buildings v14.0.0 reference: [Logical.FallingEdge](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Logical_FallingEdge.html).

Fidelity: approximate.

Falling edge via Not + OneShot (approximate).

## Niagara lowering

Stock kitControl types: Not, OneShot.

Example archive: `examples/cdl_bogs/elementary/logical_falling_edge.bog`.

LBNL replay cases: lbnl.logical.falling_edge.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Logical;
model PyBogDocs_Logical_FallingEdge "Minimal snippet for docs"
  FallingEdge inst(u1=0);
end PyBogDocs_Logical_FallingEdge;
```
