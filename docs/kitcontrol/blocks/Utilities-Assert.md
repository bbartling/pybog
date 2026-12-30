---
title: Utilities.Assert
parent: kitControl block reference
nav_exclude: true
---

# Utilities.Assert

LBNL Buildings v14.0.0 reference: [Utilities.Assert](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Utilities_Assert.html).

Fidelity: approximate.

Not exported. The block has no outputs; the archive carries no check and raises no warning when u is false. Commissioning refuses sequences that still contain Assert (including flatten provenance dropped_asserts).

## Niagara lowering

Connections are rewired without a dedicated block.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Utilities;
model PyBogDocs_Utilities_Assert "Minimal snippet for docs"
  Assert inst;
end PyBogDocs_Utilities_Assert;
```
