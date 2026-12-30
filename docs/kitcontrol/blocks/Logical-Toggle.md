---
title: Logical.Toggle
parent: kitControl block reference
nav_exclude: true
---

# Logical.Toggle

LBNL Buildings v14.0.0 reference: [Logical.Toggle](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Logical_Toggle.html).

Fidelity: simulation-only.

Offline toggle on rising u with level clear. kitControl has no toggle block, so the archive cannot be saved.

## Niagara lowering

No stock block; offline simulation uses cdlSim:Toggle.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Logical;
model PyBogDocs_Logical_Toggle "Minimal snippet for docs"
  Toggle inst;
end PyBogDocs_Logical_Toggle;
```
