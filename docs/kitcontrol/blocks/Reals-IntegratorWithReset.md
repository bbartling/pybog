---
title: Reals.IntegratorWithReset
parent: kitControl block reference
nav_exclude: true
---

# Reals.IntegratorWithReset

LBNL Buildings v14.0.0 reference: [Reals.IntegratorWithReset](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_IntegratorWithReset.html).

Fidelity: simulation-only.

No stock integrator block; offline replay only (cdl.compose.install_integrator_with_reset).

## Niagara lowering

No stock block; offline simulation uses cdlSim:IntegratorWithReset.

LBNL replay cases: lbnl.reals.integrator_reset.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals;
model PyBogDocs_Reals_IntegratorWithReset "Minimal snippet for docs"
  IntegratorWithReset inst;
end PyBogDocs_Reals_IntegratorWithReset;
```
