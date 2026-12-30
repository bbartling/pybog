---
title: Reals.MultiMax
parent: kitControl block reference
nav_exclude: true
---

# Reals.MultiMax

LBNL Buildings v14.0.0 reference: [Reals.MultiMax](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_MultiMax.html).

Fidelity: approximate.

Chained Maximum for u1..uN (cdl.compose.install_multi_max).

## Niagara lowering

Stock kitControl types: Maximum.

Example archive: `examples/cdl_bogs/elementary/reals_multi_max.bog`.

LBNL replay cases: lbnl.reals.multi_max.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals;
model PyBogDocs_Reals_MultiMax "Minimal snippet for docs"
  MultiMax inst(u1=0);
end PyBogDocs_Reals_MultiMax;
```
