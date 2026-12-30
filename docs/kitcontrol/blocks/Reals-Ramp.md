---
title: Reals.Ramp
parent: kitControl block reference
nav_exclude: true
---

# Reals.Ramp

LBNL Buildings v14.0.0 reference: [Reals.Ramp](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_Ramp.html).

Fidelity: approximate.

NumericDelay (Update Time 1 s, Max Step Size raisingSlewRate) behind a NumericSwitch on active. The delay keeps ramping while active is false; CDL restarts from u when active rises. fallingSlewRate and Td are not exported.

## Niagara lowering

Stock kitControl types: NumericDelay, NumericSwitch.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals;
model PyBogDocs_Reals_Ramp "Minimal snippet for docs"
  Ramp inst;
end PyBogDocs_Reals_Ramp;
```
