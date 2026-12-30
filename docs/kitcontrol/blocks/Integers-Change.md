---
title: Integers.Change
parent: kitControl block reference
nav_exclude: true
---

# Integers.Change

LBNL Buildings v14.0.0 reference: [Integers.Change](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Integers_Change.html).

Fidelity: simulation-only.

Offline IntegerChange (y/up/down vs pre_u_start). No stock block holds the previous integer, so the archive cannot be saved.

## Niagara lowering

No stock block; offline simulation uses cdlSim:IntegerChange.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Integers;
model PyBogDocs_Integers_Change "Minimal snippet for docs"
  Change inst;
end PyBogDocs_Integers_Change;
```
