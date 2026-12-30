---
title: Integers.Stage
parent: kitControl block reference
nav_exclude: true
---

# Integers.Stage

LBNL Buildings v14.0.0 reference: [Integers.Stage](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Integers_Stage.html).

Fidelity: simulation-only.

Offline staged enable count with hysteresis and holdDuration. kitControl has no stage block, so the archive cannot be saved.

## Niagara lowering

No stock block; offline simulation uses cdlSim:Stage.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Integers;
model PyBogDocs_Integers_Stage "Minimal snippet for docs"
  Stage inst;
end PyBogDocs_Integers_Stage;
```
