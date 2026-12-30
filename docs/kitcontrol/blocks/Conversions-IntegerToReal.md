---
title: Conversions.IntegerToReal
parent: kitControl block reference
nav_exclude: true
---

# Conversions.IntegerToReal

LBNL Buildings v14.0.0 reference: [Conversions.IntegerToReal](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Conversions_IntegerToReal.html).

Fidelity: approximate.

Pass-through multiply by 1. 65-class: qualified (commissioning STOCK, identity on signed values).

## Niagara lowering

Stock kitControl types: Multiply, NumericConst.

Example archive: `examples/cdl_bogs/official/AHUs_MultiZone_VAV_Controller.bog`.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Conversions;
model PyBogDocs_Conversions_IntegerToReal "Minimal snippet for docs"
  IntegerToReal inst;
end PyBogDocs_Conversions_IntegerToReal;
```
