---
title: Logical.Sources.TimeTable
parent: kitControl block reference
nav_exclude: true
---

# Logical.Sources.TimeTable

LBNL Buildings v14.0.0 reference: [Logical.Sources.TimeTable](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Logical_Sources_TimeTable.html).

Fidelity: simulation-only.

Offline periodic boolean timetable (constant segments). No stock source, so the archive cannot be saved.

## Niagara lowering

No stock block; offline simulation uses cdlSim:PeriodicBooleanTimeTable.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Logical.Sources;
model PyBogDocs_Logical_Sources_TimeTable "Minimal snippet for docs"
  TimeTable inst;
end PyBogDocs_Logical_Sources_TimeTable;
```
