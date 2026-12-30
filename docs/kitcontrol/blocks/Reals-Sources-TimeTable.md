---
title: Reals.Sources.TimeTable
parent: kitControl block reference
nav_exclude: true
---

# Reals.Sources.TimeTable

LBNL Buildings v14.0.0 reference: [Reals.Sources.TimeTable](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_Sources_TimeTable.html).

Fidelity: simulation-only.

Offline replay source only (single output); no stock table source, so it cannot be saved to a .bog.

## Niagara lowering

No stock block; offline simulation uses cdlSim:TimeTable.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals.Sources;
model PyBogDocs_Reals_Sources_TimeTable "Minimal snippet for docs"
  TimeTable inst;
end PyBogDocs_Reals_Sources_TimeTable;
```
