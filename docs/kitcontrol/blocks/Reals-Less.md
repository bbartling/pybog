---
title: Reals.Less
parent: kitControl block reference
nav_exclude: true
---

# Reals.Less

LBNL Buildings v14.0.0 reference: [Reals.Less](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_Less.html).

Fidelity: exact.

## Niagara lowering

Stock kitControl types: Add, And, LessThan, NumericConst, Or.

Example archive: `examples/cdl_bogs/elementary/reals_less.bog`.

LBNL replay cases: lbnl.reals.less.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals;
model PyBogDocs_Reals_Less "Minimal snippet for docs"
  Less inst(u1=0);
end PyBogDocs_Reals_Less;
```
