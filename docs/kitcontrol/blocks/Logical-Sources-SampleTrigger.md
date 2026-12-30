---
title: Logical.Sources.SampleTrigger
parent: kitControl block reference
nav_exclude: true
---

# Logical.Sources.SampleTrigger

LBNL Buildings v14.0.0 reference: [Logical.Sources.SampleTrigger](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Logical_Sources_SampleTrigger.html).

Fidelity: approximate.

MultiVibrator(period) clocks a OneShot: one pulse per period. The pulse lasts the OneShot time and ignores shift; offline replay keeps the CDL sample event.

## Niagara lowering

Stock kitControl types: MultiVibrator, OneShot.

Example archive: `examples/cdl_bogs/official/AHUs_MultiZone_VAV_Controller.bog`.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Logical.Sources;
model PyBogDocs_Logical_Sources_SampleTrigger "Minimal snippet for docs"
  SampleTrigger inst;
end PyBogDocs_Logical_Sources_SampleTrigger;
```
