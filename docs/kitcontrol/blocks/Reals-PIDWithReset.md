---
title: Reals.PIDWithReset
parent: kitControl block reference
nav_exclude: true
---

# Reals.PIDWithReset

LBNL Buildings v14.0.0 reference: [Reals.PIDWithReset](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_PIDWithReset.html).

Fidelity: approximate.

ResetIntegral link station-checked; CDL trigger→y_reset is not the same, so commissioning still refuses PIDWithReset.

## Niagara lowering

Stock kitControl types: LoopPoint.

Example archive: `examples/cdl_bogs/official/AHUs_MultiZone_VAV_Controller.bog`.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals;
model PyBogDocs_Reals_PIDWithReset "Minimal snippet for docs"
  PIDWithReset inst;
end PyBogDocs_Reals_PIDWithReset;
```
