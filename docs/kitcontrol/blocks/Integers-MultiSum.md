---
title: Integers.MultiSum
parent: kitControl block reference
nav_exclude: true
---

# Integers.MultiSum

LBNL Buildings v14.0.0 reference: [Integers.MultiSum](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Integers_MultiSum.html).

Fidelity: approximate.

Weighted multiply-add chain (cdl.compose.install_multisum).

## Niagara lowering

Stock kitControl types: Add, Multiply, NumericConst.

Example archive: `examples/cdl_bogs/elementary/integers_multi_sum.bog`.

LBNL replay cases: lbnl.integers.multi_sum.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Integers;
model PyBogDocs_Integers_MultiSum "Minimal snippet for docs"
  MultiSum inst(u1=0);
end PyBogDocs_Integers_MultiSum;
```
