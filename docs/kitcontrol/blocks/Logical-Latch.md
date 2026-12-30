---
title: Logical.Latch
parent: kitControl block reference
nav_exclude: true
---

# Logical.Latch

LBNL Buildings v14.0.0 reference: [Logical.Latch](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Logical_Latch.html).

Fidelity: approximate.

Set/clear loop: And(Not(clr), Or(OneShot(u), y)). Offline the OneShot is a one-step pulse (CDL edge); on a station it lasts its time slot.

## Niagara lowering

Stock kitControl types: And, Not, OneShot, Or.

Example archive: `examples/cdl_bogs/elementary/logical_latch.bog`.

LBNL replay cases: lbnl.logical.latch.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Logical;
model PyBogDocs_Logical_Latch "Minimal snippet for docs"
  Latch inst(u1=0);
end PyBogDocs_Logical_Latch;
```
