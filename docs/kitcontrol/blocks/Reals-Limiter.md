---
title: Reals.Limiter
parent: kitControl block reference
nav_exclude: true
---

# Reals.Limiter

LBNL Buildings v14.0.0 reference: [Reals.Limiter](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_Limiter.html).

Fidelity: approximate.

Composed from Maximum + Minimum with parameter constants (see cdl.compose).

## Niagara lowering

Stock kitControl types: Maximum, Minimum, NumericConst.

Example archive: `examples/cdl_bogs/elementary/reals_limiter.bog`.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals;
model PyBogDocs_Reals_Limiter "Minimal snippet for docs"
  Limiter inst(u1=0);
end PyBogDocs_Reals_Limiter;
```
