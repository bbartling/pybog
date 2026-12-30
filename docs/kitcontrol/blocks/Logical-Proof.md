---
title: Logical.Proof
parent: kitControl block reference
nav_exclude: true
---

# Logical.Proof

LBNL Buildings v14.0.0 reference: [Logical.Proof](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Logical_Proof.html).

Fidelity: simulation-only.

Offline command/feedback proof (yLocFal / yLocTru) with debounce and feedbackDelay. kitControl has no equivalent, so the archive cannot be saved.

## Niagara lowering

No stock block; offline simulation uses cdlSim:Proof.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Logical;
model PyBogDocs_Logical_Proof "Minimal snippet for docs"
  Proof inst;
end PyBogDocs_Logical_Proof;
```
