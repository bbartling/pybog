---
title: Reals.Sources.CalendarTime
parent: kitControl block reference
nav_exclude: true
---

# Reals.Sources.CalendarTime

LBNL Buildings v14.0.0 reference: [Reals.Sources.CalendarTime](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_Sources_CalendarTime.html).

Fidelity: simulation-only.

Offline calendar fields (year/month/day/hour/minute/weekDay) from simulation time. kitControl CurrentTime outputs AbsTime instead, so the archive cannot be saved.

## Niagara lowering

No stock block; offline simulation uses cdlSim:CalendarTime.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals.Sources;
model PyBogDocs_Reals_Sources_CalendarTime "Minimal snippet for docs"
  CalendarTime inst;
end PyBogDocs_Reals_Sources_CalendarTime;
```
