---
title: Reals.MovingAverage
parent: kitControl block reference
nav_exclude: true
---

# Reals.MovingAverage

LBNL Buildings v14.0.0 reference: [Reals.MovingAverage](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_MovingAverage.html).

Fidelity: simulation-only.

Offline moving average over delta (integral window). kitControl has no signal history block, so the archive cannot be saved.

## Niagara lowering

No stock block; offline simulation uses cdlSim:MovingAverage.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals;
model PyBogDocs_Reals_MovingAverage "Minimal snippet for docs"
  MovingAverage inst;
end PyBogDocs_Reals_MovingAverage;
```
