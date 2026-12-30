---
title: Integers.Abs
parent: kitControl block reference
nav_exclude: true
---

# Integers.Abs

LBNL Buildings v14.0.0 reference: [Integers.Abs](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Integers_Abs.html).

Fidelity: approximate.

Numeric wire-sheet block; integer overflow rules differ.

## Niagara lowering

Stock kitControl types: AbsValue.

Example archive: `examples/cdl_bogs/elementary/integers_abs.bog`.

LBNL replay cases: lbnl.integers.abs.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Integers;
model PyBogDocs_Integers_Abs "Minimal snippet for docs"
  Abs inst(u1=0);
end PyBogDocs_Integers_Abs;
```
