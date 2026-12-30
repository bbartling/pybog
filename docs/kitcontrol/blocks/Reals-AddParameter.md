---
title: Reals.AddParameter
parent: kitControl block reference
nav_exclude: true
---

# Reals.AddParameter

LBNL Buildings v14.0.0 reference: [Reals.AddParameter](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_AddParameter.html).

Fidelity: approximate.

Add with a NumericConst parameter (cdl.compose.install_add_parameter).

## Niagara lowering

Stock kitControl types: Add, NumericConst.

Example archive: `examples/cdl_bogs/elementary/reals_add_parameter.bog`.

LBNL replay cases: lbnl.reals.add_parameter.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals;
model PyBogDocs_Reals_AddParameter "Minimal snippet for docs"
  AddParameter inst(u1=0);
end PyBogDocs_Reals_AddParameter;
```
