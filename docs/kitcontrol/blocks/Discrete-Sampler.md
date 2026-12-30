---
title: Discrete.Sampler
parent: kitControl block reference
nav_exclude: true
---

# Discrete.Sampler

LBNL Buildings v14.0.0 reference: [Discrete.Sampler](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Discrete_Sampler.html).

Fidelity: approximate.

SampleTrigger (MultiVibrator+OneShot) clocks NumericLatch; samplePeriod drives the vibrator. Station AD-quiet and latch hold verified 2026-12-12; commissioning still blocked (SampleTrigger offline_substitute: shift/pulse).

## Niagara lowering

Stock kitControl types: MultiVibrator, NumericLatch, OneShot.

Example archive: `examples/cdl_bogs/official/AHUs_MultiZone_VAV_Controller.bog`.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Discrete;
model PyBogDocs_Discrete_Sampler "Minimal snippet for docs"
  Sampler inst;
end PyBogDocs_Discrete_Sampler;
```
