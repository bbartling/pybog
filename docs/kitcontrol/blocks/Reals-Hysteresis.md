---
title: Reals.Hysteresis
parent: kitControl block reference
nav_exclude: true
---

# Reals.Hysteresis

LBNL Buildings v14.0.0 reference: [Reals.Hysteresis](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_Hysteresis.html).

Fidelity: approximate.

Composed set/hold loop: Or(u > uHigh, And(y, not u < uLow)); pre_y_start=true is not carried by the archive.

## Niagara lowering

Stock kitControl types: And, GreaterThan, LessThan, Not, NumericConst, Or.

Example archive: `examples/cdl_bogs/elementary/reals_hysteresis.bog`.

LBNL replay cases: lbnl.reals.hysteresis.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals;
model PyBogDocs_Reals_Hysteresis "Minimal snippet for docs"
  Hysteresis inst(u1=0);
end PyBogDocs_Reals_Hysteresis;
```
