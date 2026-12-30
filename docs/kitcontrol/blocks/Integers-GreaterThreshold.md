---
title: Integers.GreaterThreshold
parent: kitControl block reference
nav_exclude: true
---

# Integers.GreaterThreshold

LBNL Buildings v14.0.0 reference: [Integers.GreaterThreshold](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Integers_GreaterThreshold.html).

Fidelity: approximate.

GreaterThan vs NumericConst t.

## Niagara lowering

Stock kitControl types: GreaterThan, NumericConst.

Example archive: `examples/cdl_bogs/elementary/integers_greater_threshold.bog`.

LBNL replay cases: lbnl.integers.greater_threshold.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Integers;
model PyBogDocs_Integers_GreaterThreshold "Minimal snippet for docs"
  GreaterThreshold inst(u1=0);
end PyBogDocs_Integers_GreaterThreshold;
```
