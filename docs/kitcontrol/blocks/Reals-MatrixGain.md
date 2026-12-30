---
title: Reals.MatrixGain
parent: kitControl block reference
nav_exclude: true
---

# Reals.MatrixGain

LBNL Buildings v14.0.0 reference: [Reals.MatrixGain](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_MatrixGain.html).

Fidelity: exact.

One weighted multiply-add chain per output row (cdl.compose.install_matrix_gain).

## Niagara lowering

Stock kitControl types: Add, Multiply, NumericConst.

Example archive: `examples/cdl_bogs/official/AHUs_MultiZone_VAV_SetPoints_OutdoorAirFlow_ASHRAE62_1_SumZone.bog`.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals;
model PyBogDocs_Reals_MatrixGain "Minimal snippet for docs"
  MatrixGain inst;
end PyBogDocs_Reals_MatrixGain;
```
