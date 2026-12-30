---
title: Reals.LimitSlewRate
parent: kitControl block reference
nav_exclude: true
---

# Reals.LimitSlewRate

LBNL Buildings v14.0.0 reference: [Reals.LimitSlewRate](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_LimitSlewRate.html).

Fidelity: approximate.

Rate limit via NumericDelay maxStepSize (sample period required).

## Niagara lowering

Stock kitControl types: NumericDelay.

Example archive: `examples/cdl_bogs/elementary/reals_limit_slew_rate.bog`.

LBNL replay cases: lbnl.reals.limit_slew.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals;
model PyBogDocs_Reals_LimitSlewRate "Minimal snippet for docs"
  LimitSlewRate inst(u1=0);
end PyBogDocs_Reals_LimitSlewRate;
```
