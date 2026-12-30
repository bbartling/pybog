---
title: Integers.LessThreshold
parent: kitControl block reference
nav_exclude: true
---

# Integers.LessThreshold

LBNL Buildings v14.0.0 reference: [Integers.LessThreshold](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Integers_LessThreshold.html).

Fidelity: approximate.

LessThan vs NumericConst t.

## Niagara lowering

Stock kitControl types: LessThan, NumericConst.

Example archive: `examples/cdl_bogs/elementary/integers_less_threshold.bog`.

LBNL replay cases: lbnl.integers.less_threshold.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Integers;
model PyBogDocs_Integers_LessThreshold "Minimal snippet for docs"
  LessThreshold inst(u1=0);
end PyBogDocs_Integers_LessThreshold;
```
