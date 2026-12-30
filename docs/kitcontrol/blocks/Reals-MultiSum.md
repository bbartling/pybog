---
title: Reals.MultiSum
parent: kitControl block reference
nav_exclude: true
---

# Reals.MultiSum

LBNL Buildings v14.0.0 reference: [Reals.MultiSum](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_MultiSum.html).

Fidelity: exact.

Weighted sum via multiply-add chain (cdl.compose.install_multisum).

## Niagara lowering

Stock kitControl types: Add, Multiply, NumericConst.

Example archive: `examples/cdl_bogs/official/AHUs_MultiZone_VAV_SetPoints_OutdoorAirFlow_ASHRAE62_1_SumZone.bog`.

LBNL replay cases: lbnl.reals.multisum.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals;
model PyBogDocs_Reals_MultiSum "Minimal snippet for docs"
  MultiSum inst;
end PyBogDocs_Reals_MultiSum;
```
