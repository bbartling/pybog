---
title: Integers.GreaterEqualThreshold
parent: kitControl block reference
nav_exclude: true
---

# Integers.GreaterEqualThreshold

LBNL Buildings v14.0.0 reference: [Integers.GreaterEqualThreshold](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Integers_GreaterEqualThreshold.html).

Fidelity: approximate.

GreaterThanEqual vs NumericConst t.

## Niagara lowering

Stock kitControl types: GreaterThanEqual, NumericConst.

Example archive: `examples/cdl_bogs/elementary/integers_greater_equal_threshold.bog`.

LBNL replay cases: lbnl.integers.greater_equal_threshold.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Integers;
model PyBogDocs_Integers_GreaterEqualThreshold "Minimal snippet for docs"
  GreaterEqualThreshold inst(u1=0);
end PyBogDocs_Integers_GreaterEqualThreshold;
```
