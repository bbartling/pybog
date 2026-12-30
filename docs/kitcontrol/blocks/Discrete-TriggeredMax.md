---
title: Discrete.TriggeredMax
parent: kitControl block reference
nav_exclude: true
---

# Discrete.TriggeredMax

LBNL Buildings v14.0.0 reference: [Discrete.TriggeredMax](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Discrete_TriggeredMax.html).

Fidelity: simulation-only.

Offline max |u| sampled on rising trigger. No stock hold-max block, so the archive cannot be saved.

## Niagara lowering

No stock block; offline simulation uses cdlSim:TriggeredMax.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Discrete;
model PyBogDocs_Discrete_TriggeredMax "Minimal snippet for docs"
  TriggeredMax inst;
end PyBogDocs_Discrete_TriggeredMax;
```
