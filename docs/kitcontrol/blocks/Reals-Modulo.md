---
title: Reals.Modulo
parent: kitControl block reference
nav_exclude: true
---

# Reals.Modulo

LBNL Buildings v14.0.0 reference: [Reals.Modulo](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_Modulo.html).

Fidelity: approximate.

Equal for positive operands; the sign of the stock result for a negative operand is not documented.

## Niagara lowering

Stock kitControl types: Modulus.

Example archive: `examples/cdl_bogs/elementary/reals_modulo.bog`.

LBNL replay cases: lbnl.reals.modulo.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals;
model PyBogDocs_Reals_Modulo "Minimal snippet for docs"
  Modulo inst(u1=0);
end PyBogDocs_Reals_Modulo;
```
