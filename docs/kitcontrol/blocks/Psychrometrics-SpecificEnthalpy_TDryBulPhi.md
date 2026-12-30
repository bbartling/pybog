---
title: Psychrometrics.SpecificEnthalpy_TDryBulPhi
parent: kitControl block reference
nav_exclude: true
---

# Psychrometrics.SpecificEnthalpy_TDryBulPhi

LBNL Buildings v14.0.0 reference: [Psychrometrics.SpecificEnthalpy_TDryBulPhi](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Psychrometrics_SpecificEnthalpy_TDryBulPhi.html).

Fidelity: approximate.

Stock Psychrometric is the wire-sheet stand-in; CDL enthalpy algorithm is used offline.

## Niagara lowering

Stock kitControl types: Psychrometric.

Example archive: `examples/cdl_bogs/elementary/psychrometrics_enthalpy.bog`.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Psychrometrics;
model PyBogDocs_Psychrometrics_SpecificEnthalpy_TDryBulPhi "Minimal snippet for docs"
  SpecificEnthalpy_TDryBulPhi inst(u1=0);
end PyBogDocs_Psychrometrics_SpecificEnthalpy_TDryBulPhi;
```
