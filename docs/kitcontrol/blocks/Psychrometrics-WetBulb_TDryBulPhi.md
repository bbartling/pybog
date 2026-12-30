---
title: Psychrometrics.WetBulb_TDryBulPhi
parent: kitControl block reference
nav_exclude: true
---

# Psychrometrics.WetBulb_TDryBulPhi

LBNL Buildings v14.0.0 reference: [Psychrometrics.WetBulb_TDryBulPhi](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Psychrometrics_WetBulb_TDryBulPhi.html).

Fidelity: approximate.

Stock Psychrometric is the wire-sheet stand-in; CDL Kelvin / fraction-RH algorithm is used offline.

## Niagara lowering

Stock kitControl types: Psychrometric.

Example archive: `examples/cdl_bogs/elementary/psychrometrics_wetbulb.bog`.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Psychrometrics;
model PyBogDocs_Psychrometrics_WetBulb_TDryBulPhi "Minimal snippet for docs"
  WetBulb_TDryBulPhi inst(u1=0);
end PyBogDocs_Psychrometrics_WetBulb_TDryBulPhi;
```
