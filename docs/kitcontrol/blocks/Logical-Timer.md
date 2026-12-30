---
title: Logical.Timer
parent: kitControl block reference
nav_exclude: true
---

# Logical.Timer

LBNL Buildings v14.0.0 reference: [Logical.Timer](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Logical_Timer.html).

Fidelity: approximate.

passed = BooleanDelay(On Delay t, Off Delay 0) when only passed is used; sequences that wire y use offline cdlSim:Timer (archive not stock-saveable).

## Niagara lowering

Stock kitControl types: BooleanDelay.

Example archive: `examples/cdl_bogs/elementary/logical_timer.bog`.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Logical;
model PyBogDocs_Logical_Timer "Minimal snippet for docs"
  Timer inst(u1=0);
end PyBogDocs_Logical_Timer;
```
