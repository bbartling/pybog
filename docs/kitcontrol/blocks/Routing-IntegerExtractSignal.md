---
title: Routing.IntegerExtractSignal
parent: kitControl block reference
nav_exclude: true
---

# Routing.IntegerExtractSignal

LBNL Buildings v14.0.0 reference: [Routing.IntegerExtractSignal](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Routing_IntegerExtractSignal.html).

Fidelity: exact.

Folded into links: every y[i] is wired from the block that drives u[extract[i]].

## Niagara lowering

Connections are rewired without a dedicated block.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Routing;
model PyBogDocs_Routing_IntegerExtractSignal "Minimal snippet for docs"
  IntegerExtractSignal inst;
end PyBogDocs_Routing_IntegerExtractSignal;
```
