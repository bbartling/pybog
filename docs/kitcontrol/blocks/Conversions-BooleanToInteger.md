---
title: Conversions.BooleanToInteger
parent: kitControl block reference
nav_exclude: true
---

# Conversions.BooleanToInteger

LBNL Buildings v14.0.0 reference: [Conversions.BooleanToInteger](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Conversions_BooleanToInteger.html).

Fidelity: approximate.

NumericSwitch with integerTrue/integerFalse constants. 65-class: qualified (commissioning STOCK, LBNL boolean_to_integer).

## Niagara lowering

Stock kitControl types: NumericConst, NumericSwitch.

Example archive: `examples/cdl_bogs/elementary/conversion_boolean_to_integer.bog`.

LBNL replay cases: lbnl.conversions.boolean_to_integer.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Conversions;
model PyBogDocs_Conversions_BooleanToInteger "Minimal snippet for docs"
  BooleanToInteger inst(u1=0);
end PyBogDocs_Conversions_BooleanToInteger;
```
