---
title: Integers.Sources.TimeTable
parent: kitControl block reference
nav_exclude: true
---

# Integers.Sources.TimeTable

LBNL Buildings v14.0.0 reference: [Integers.Sources.TimeTable](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Integers_Sources_TimeTable.html).

Fidelity: simulation-only.

Offline periodic integer timetable (constant segments). No stock source, so the archive cannot be saved.

## Niagara lowering

No stock block; offline simulation uses cdlSim:PeriodicTimeTable.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Integers.Sources;
model PyBogDocs_Integers_Sources_TimeTable "Minimal snippet for docs"
  TimeTable inst;
end PyBogDocs_Integers_Sources_TimeTable;
```
