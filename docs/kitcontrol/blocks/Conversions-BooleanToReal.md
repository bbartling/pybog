---
title: Conversions.BooleanToReal
parent: kitControl block reference
nav_exclude: true
---

# Conversions.BooleanToReal

LBNL Buildings v14.0.0 reference: [Conversions.BooleanToReal](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Conversions_BooleanToReal.html).

Fidelity: approximate.

NumericSwitch with 0/1 (or parameter) constants. 65-class: qualified (commissioning STOCK, default and nondefault parameters).

## Niagara lowering

Stock kitControl types: NumericConst, NumericSwitch.

Example archive: `examples/cdl_bogs/elementary/conversion_boolean_to_real.bog`.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Conversions;
model PyBogDocs_Conversions_BooleanToReal "Minimal snippet for docs"
  BooleanToReal inst(u1=0);
end PyBogDocs_Conversions_BooleanToReal;
```
