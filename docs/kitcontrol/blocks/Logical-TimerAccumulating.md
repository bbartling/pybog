---
title: Logical.TimerAccumulating
parent: kitControl block reference
nav_exclude: true
---

# Logical.TimerAccumulating

LBNL Buildings v14.0.0 reference: [Logical.TimerAccumulating](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Logical_TimerAccumulating.html).

Fidelity: simulation-only.

Offline accumulated on-time with reset (y / passed). kitControl has no elapsed-time output block, so the archive cannot be saved.

## Niagara lowering

No stock block; offline simulation uses cdlSim:TimerAccumulating.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Logical;
model PyBogDocs_Logical_TimerAccumulating "Minimal snippet for docs"
  TimerAccumulating inst;
end PyBogDocs_Logical_TimerAccumulating;
```
