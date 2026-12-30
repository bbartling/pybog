---
title: Reals.MultiMin
parent: kitControl block reference
nav_exclude: true
---

# Reals.MultiMin

LBNL Buildings v14.0.0 reference: [Reals.MultiMin](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_MultiMin.html).

Fidelity: approximate.

Chained Minimum for u1..uN (cdl.compose.install_multi_min).

## Niagara lowering

Stock kitControl types: Minimum.

Example archive: `examples/cdl_bogs/elementary/reals_multi_min.bog`.

LBNL replay cases: lbnl.reals.multi_min.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals;
model PyBogDocs_Reals_MultiMin "Minimal snippet for docs"
  MultiMin inst(u1=0);
end PyBogDocs_Reals_MultiMin;
```
