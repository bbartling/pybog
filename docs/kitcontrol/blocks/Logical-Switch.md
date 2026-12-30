---
title: Logical.Switch
parent: kitControl block reference
nav_exclude: true
---

# Logical.Switch

LBNL Buildings v14.0.0 reference: [Logical.Switch](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Logical_Switch.html).

Fidelity: exact.

## Niagara lowering

Stock kitControl types: BooleanSwitch.

Example archive: `examples/cdl_bogs/elementary/logical_switch.bog`.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Logical;
model PyBogDocs_Logical_Switch "Minimal snippet for docs"
  Switch inst(u1=0);
end PyBogDocs_Logical_Switch;
```
