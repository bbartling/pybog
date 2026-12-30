---
title: Utilities.SunRiseSet
parent: kitControl block reference
nav_exclude: true
---

# Utilities.SunRiseSet

LBNL Buildings v14.0.0 reference: [Utilities.SunRiseSet](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Utilities_SunRiseSet.html).

Fidelity: simulation-only.

Offline next sunrise/sunset and sunUp from lat/lon/timZon. kitControl has no solar block, so the archive cannot be saved.

## Niagara lowering

No stock block; offline simulation uses cdlSim:SunRiseSet.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Utilities;
model PyBogDocs_Utilities_SunRiseSet "Minimal snippet for docs"
  SunRiseSet inst;
end PyBogDocs_Utilities_SunRiseSet;
```
