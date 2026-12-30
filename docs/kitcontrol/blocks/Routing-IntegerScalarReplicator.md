---
title: Routing.IntegerScalarReplicator
parent: kitControl block reference
nav_exclude: true
---

# Routing.IntegerScalarReplicator

LBNL Buildings v14.0.0 reference: [Routing.IntegerScalarReplicator](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Routing_IntegerScalarReplicator.html).

Fidelity: exact.

Folded into links: every y[i] is wired from the block that drives u.

## Niagara lowering

Connections are rewired without a dedicated block.

Example archive: `examples/cdl_bogs/official/Plants_Chillers_Staging_Processes_Subsequences_DisableChiller.bog`.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Routing;
model PyBogDocs_Routing_IntegerScalarReplicator "Minimal snippet for docs"
  IntegerScalarReplicator inst;
end PyBogDocs_Routing_IntegerScalarReplicator;
```
