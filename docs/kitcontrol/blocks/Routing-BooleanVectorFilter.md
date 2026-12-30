---
title: Routing.BooleanVectorFilter
parent: kitControl block reference
nav_exclude: true
---

# Routing.BooleanVectorFilter

LBNL Buildings v14.0.0 reference: [Routing.BooleanVectorFilter](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Routing_BooleanVectorFilter.html).

Fidelity: exact.

Folded into links: y[i] is wired from the block that drives the i-th u whose msk element is true.

## Niagara lowering

Connections are rewired without a dedicated block.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Routing;
model PyBogDocs_Routing_BooleanVectorFilter "Minimal snippet for docs"
  BooleanVectorFilter inst;
end PyBogDocs_Routing_BooleanVectorFilter;
```
