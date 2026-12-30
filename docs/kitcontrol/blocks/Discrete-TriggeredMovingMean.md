---
title: Discrete.TriggeredMovingMean
parent: kitControl block reference
nav_exclude: true
---

# Discrete.TriggeredMovingMean

LBNL Buildings v14.0.0 reference: [Discrete.TriggeredMovingMean](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Discrete_TriggeredMovingMean.html).

Fidelity: simulation-only.

Offline mean of last n trigger samples. No stock sample-history block, so the archive cannot be saved.

## Niagara lowering

No stock block; offline simulation uses cdlSim:TriggeredMovingMean.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Discrete;
model PyBogDocs_Discrete_TriggeredMovingMean "Minimal snippet for docs"
  TriggeredMovingMean inst;
end PyBogDocs_Discrete_TriggeredMovingMean;
```
