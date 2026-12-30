---
title: Logical.Change
parent: kitControl block reference
nav_exclude: true
---

# Logical.Change

LBNL Buildings v14.0.0 reference: [Logical.Change](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Logical_Change.html).

Fidelity: approximate.

OneShot(u) OR OneShot(not u); offline each OneShot is a one-step pulse.

## Niagara lowering

Stock kitControl types: Not, OneShot, Or.

Example archive: `examples/cdl_bogs/elementary/logical_change.bog`.

LBNL replay cases: lbnl.logical.change.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Logical;
model PyBogDocs_Logical_Change "Minimal snippet for docs"
  Change inst(u1=0);
end PyBogDocs_Logical_Change;
```
