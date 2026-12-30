---
title: Routing.RealScalarReplicator
parent: kitControl block reference
nav_exclude: true
---

# Routing.RealScalarReplicator

LBNL Buildings v14.0.0 reference: [Routing.RealScalarReplicator](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Routing_RealScalarReplicator.html).

Fidelity: exact.

Folded into links: every y[i] is wired from the block that drives u.

## Niagara lowering

Connections are rewired without a dedicated block.

Example archive: `examples/cdl_bogs/official/Plants_Chillers_Pumps_ChilledWater_Subsequences_LocalDp_setpoint.bog`.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Routing;
model PyBogDocs_Routing_RealScalarReplicator "Minimal snippet for docs"
  RealScalarReplicator inst;
end PyBogDocs_Routing_RealScalarReplicator;
```
