---
title: Routing.BooleanScalarReplicator
parent: kitControl block reference
nav_exclude: true
---

# Routing.BooleanScalarReplicator

LBNL Buildings v14.0.0 reference: [Routing.BooleanScalarReplicator](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Routing_BooleanScalarReplicator.html).

Fidelity: exact.

Folded into links: every y[i] is wired from the block that drives u.

## Niagara lowering

Connections are rewired without a dedicated block.

Example archive: `examples/cdl_bogs/official/Plants_Chillers_Generic_PlantEnable_DisableChillers.bog`.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Routing;
model PyBogDocs_Routing_BooleanScalarReplicator "Minimal snippet for docs"
  BooleanScalarReplicator inst;
end PyBogDocs_Routing_BooleanScalarReplicator;
```
