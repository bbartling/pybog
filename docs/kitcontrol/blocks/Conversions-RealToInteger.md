---
title: Conversions.RealToInteger
parent: kitControl block reference
nav_exclude: true
---

# Conversions.RealToInteger

LBNL Buildings v14.0.0 reference: [Conversions.RealToInteger](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Conversions_RealToInteger.html).

Fidelity: approximate.

Round half away from zero composed from stock math (same as Reals.Round with n=0). 65-class: qualified (commissioning STOCK, LBNL real_to_integer).

## Niagara lowering

Stock kitControl types: AbsValue, Add, GreaterThan, Modulus, Multiply, NumericConst, NumericSwitch, Subtract.

Example archive: `examples/cdl_bogs/elementary/conversion_real_to_integer.bog`.

LBNL replay cases: lbnl.conversions.real_to_integer.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Conversions;
model PyBogDocs_Conversions_RealToInteger "Minimal snippet for docs"
  RealToInteger inst(u1=0);
end PyBogDocs_Conversions_RealToInteger;
```
