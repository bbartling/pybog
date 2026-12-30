---
title: Logical.TrueFalseHold
parent: kitControl block reference
nav_exclude: true
---

# Logical.TrueFalseHold

LBNL Buildings v14.0.0 reference: [Logical.TrueFalseHold](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Logical_TrueFalseHold.html).

Fidelity: approximate.

OneShot true/false hold windows on y with And/Or/Not; station AD-quiet 2026-12-12 on startup_oneshot_delay.bog; start-up hold (pre(y) = u) still blocks commissioning until cold-start edge is recorded explicitly.

## Niagara lowering

Stock kitControl types: And, Not, OneShot, Or.

Example archive: `examples/cdl_bogs/official/AHUs_MultiZone_VAV_Controller.bog`.

LBNL replay cases: lbnl.logical.true_false_hold.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Logical;
model PyBogDocs_Logical_TrueFalseHold "Minimal snippet for docs"
  TrueFalseHold inst;
end PyBogDocs_Logical_TrueFalseHold;
```
