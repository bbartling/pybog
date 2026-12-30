---
title: Reals.Round
parent: kitControl block reference
nav_exclude: true
---

# Reals.Round

LBNL Buildings v14.0.0 reference: [Reals.Round](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_Round.html).

Fidelity: approximate.

Round half away from zero from stock Multiply/AbsValue/Add/Modulus/Subtract/GreaterThan/NumericSwitch/Divide.

## Niagara lowering

Stock kitControl types: AbsValue, Add, Divide, GreaterThan, Modulus, Multiply, NumericConst, NumericSwitch, Subtract.

Example archive: `examples/cdl_bogs/elementary/reals_round.bog`.

LBNL replay cases: lbnl.reals.round.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals;
model PyBogDocs_Reals_Round "Minimal snippet for docs"
  Round inst(u1=0);
end PyBogDocs_Reals_Round;
```
