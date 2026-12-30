---
title: Reals.Switch
parent: kitControl block reference
nav_exclude: true
---

# Reals.Switch

LBNL Buildings v14.0.0 reference: [Reals.Switch](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_Switch.html).

Fidelity: approximate.

CDL real switch maps to NumericSwitch (u2 → inSwitch, u1/u3 → inTrue/inFalse).

## Niagara lowering

Stock kitControl types: NumericSwitch.

Example archive: `examples/cdl_bogs/elementary/reals_switch.bog`.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals;
model PyBogDocs_Reals_Switch "Minimal snippet for docs"
  Switch inst(u1=0);
end PyBogDocs_Reals_Switch;
```
