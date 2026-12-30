---
title: Reals.MultiplyByParameter
parent: kitControl block reference
nav_exclude: true
---

# Reals.MultiplyByParameter

LBNL Buildings v14.0.0 reference: [Reals.MultiplyByParameter](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_MultiplyByParameter.html).

Fidelity: approximate.

CDL MultiplyByParameter is single input x parameter; mapped to Multiply with a NumericConst.

## Niagara lowering

Stock kitControl types: Multiply, NumericConst.

Example archive: `examples/cdl_bogs/official/AHUs_MultiZone_VAV_Controller.bog`.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals;
model PyBogDocs_Reals_MultiplyByParameter "Minimal snippet for docs"
  MultiplyByParameter inst;
end PyBogDocs_Reals_MultiplyByParameter;
```
