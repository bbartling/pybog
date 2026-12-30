---
title: Integers.LessEqualThreshold
parent: kitControl block reference
nav_exclude: true
---

# Integers.LessEqualThreshold

LBNL Buildings v14.0.0 reference: [Integers.LessEqualThreshold](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Integers_LessEqualThreshold.html).

Fidelity: approximate.

LessThanEqual vs NumericConst t.

## Niagara lowering

Stock kitControl types: LessThanEqual, NumericConst.

Example archive: `examples/cdl_bogs/elementary/integers_less_equal_threshold.bog`.

LBNL replay cases: lbnl.integers.less_equal_threshold.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Integers;
model PyBogDocs_Integers_LessEqualThreshold "Minimal snippet for docs"
  LessEqualThreshold inst(u1=0);
end PyBogDocs_Integers_LessEqualThreshold;
```
