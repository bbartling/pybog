---
title: Logical.VariablePulse
parent: kitControl block reference
nav_exclude: true
---

# Logical.VariablePulse

LBNL Buildings v14.0.0 reference: [Logical.VariablePulse](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Logical_VariablePulse.html).

Fidelity: simulation-only.

Offline boolean pulse whose width follows u (period / deltaU / minTruFalHol). kitControl has no equivalent, so the archive cannot be saved.

## Niagara lowering

No stock block; offline simulation uses cdlSim:VariablePulse.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Logical;
model PyBogDocs_Logical_VariablePulse "Minimal snippet for docs"
  VariablePulse inst;
end PyBogDocs_Logical_VariablePulse;
```
