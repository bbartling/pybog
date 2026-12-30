---
title: Reals.Sort
parent: kitControl block reference
nav_exclude: true
---

# Reals.Sort

LBNL Buildings v14.0.0 reference: [Reals.Sort](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_Sort.html).

Fidelity: simulation-only.

Offline sorted vector y and 1-based indices yIdx (nin ≤ 10). kitControl has no sort block, so the archive cannot be saved.

## Niagara lowering

No stock block; offline simulation uses cdlSim:Sort.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals;
model PyBogDocs_Reals_Sort "Minimal snippet for docs"
  Sort inst;
end PyBogDocs_Reals_Sort;
```
