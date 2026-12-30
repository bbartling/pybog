---
title: Discrete.UnitDelay
parent: kitControl block reference
nav_exclude: true
---

# Discrete.UnitDelay

LBNL Buildings v14.0.0 reference: [Discrete.UnitDelay](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Discrete_UnitDelay.html).

Fidelity: approximate.

Placeholder only: samplePeriod and y_start are not exported.

## Niagara lowering

Stock kitControl types: NumericDelay.

Example archive: `examples/cdl_bogs/elementary/discrete_unit_delay.bog`.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Discrete;
model PyBogDocs_Discrete_UnitDelay "Minimal snippet for docs"
  UnitDelay inst(u1=0);
end PyBogDocs_Discrete_UnitDelay;
```
