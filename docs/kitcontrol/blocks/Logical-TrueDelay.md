---
title: Logical.TrueDelay
parent: kitControl block reference
nav_exclude: true
---

# Logical.TrueDelay

LBNL Buildings v14.0.0 reference: [Logical.TrueDelay](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Logical_TrueDelay.html).

Fidelity: approximate.

delayOnInit=true is BooleanDelay(On Delay delayTime, Off Delay 0). delayOnInit=false (default, delayTime>0) ORs that delay with a hold armed by a 1 ms start-up OneShot so a true input at enable passes immediately; a rise after that window still waits. Cold-start station-checked 2026-12-13; OneShot arm window narrowed after Codex overlap review.

## Niagara lowering

Stock kitControl types: And, BooleanConst, BooleanDelay, OneShot, Or.

Example archive: `examples/cdl_bogs/official/AHUs_MultiZone_VAV_Controller.bog`.

LBNL replay cases: lbnl.logical.true_delay.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Logical;
model PyBogDocs_Logical_TrueDelay "Minimal snippet for docs"
  TrueDelay inst;
end PyBogDocs_Logical_TrueDelay;
```
