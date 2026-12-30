---
title: Integers.OnCounter
parent: kitControl block reference
nav_exclude: true
---

# Integers.OnCounter

LBNL Buildings v14.0.0 reference: [Integers.OnCounter](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Integers_OnCounter.html).

Fidelity: simulation-only.

Offline rising-edge counter with y_start reset. kitControl Counter Clear always sets 0 (not y_start), so the archive cannot be saved.

## Niagara lowering

No stock block; offline simulation uses cdlSim:OnCounter.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Integers;
model PyBogDocs_Integers_OnCounter "Minimal snippet for docs"
  OnCounter inst;
end PyBogDocs_Integers_OnCounter;
```
