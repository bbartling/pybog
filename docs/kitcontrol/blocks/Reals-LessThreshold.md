---
title: Reals.LessThreshold
parent: kitControl block reference
nav_exclude: true
---

# Reals.LessThreshold

LBNL Buildings v14.0.0 reference: [Reals.LessThreshold](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_LessThreshold.html).

Fidelity: approximate.

LessThan vs NumericConst t; hysteresis h simulated offline.

## Niagara lowering

Stock kitControl types: And, LessThan, NumericConst, Or.

Example archive: `examples/cdl_bogs/elementary/reals_less_threshold.bog`.

LBNL replay cases: lbnl.reals.less_threshold.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals;
model PyBogDocs_Reals_LessThreshold "Minimal snippet for docs"
  LessThreshold inst(u1=0);
end PyBogDocs_Reals_LessThreshold;
```
