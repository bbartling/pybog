---
title: Reals.Derivative
parent: kitControl block reference
nav_exclude: true
---

# Reals.Derivative

LBNL Buildings v14.0.0 reference: [Reals.Derivative](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_Derivative.html).

Fidelity: approximate.

Stock Derivative is the wire-sheet stand-in; official filtered CDL algorithm is used offline.

## Niagara lowering

Stock kitControl types: Derivative.

Example archive: `examples/cdl_bogs/elementary/reals_derivative.bog`.

LBNL replay cases: lbnl.reals.derivative.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals;
model PyBogDocs_Reals_Derivative "Minimal snippet for docs"
  Derivative inst(u1=0);
end PyBogDocs_Reals_Derivative;
```
