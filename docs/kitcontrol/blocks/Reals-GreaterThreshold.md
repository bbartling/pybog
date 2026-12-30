---
title: Reals.GreaterThreshold
parent: kitControl block reference
nav_exclude: true
---

# Reals.GreaterThreshold

LBNL Buildings v14.0.0 reference: [Reals.GreaterThreshold](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_GreaterThreshold.html).

Fidelity: approximate.

GreaterThan vs NumericConst t; hysteresis h simulated offline.

## Niagara lowering

Stock kitControl types: And, GreaterThan, NumericConst, Or.

Example archive: `examples/cdl_bogs/elementary/reals_greater_threshold.bog`.

LBNL replay cases: lbnl.reals.greater_threshold.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals;
model PyBogDocs_Reals_GreaterThreshold "Minimal snippet for docs"
  GreaterThreshold inst(u1=0);
end PyBogDocs_Reals_GreaterThreshold;
```
