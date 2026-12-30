---
title: Discrete.TriggeredSampler
parent: kitControl block reference
nav_exclude: true
---

# Discrete.TriggeredSampler

LBNL Buildings v14.0.0 reference: [Discrete.TriggeredSampler](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Discrete_TriggeredSampler.html).

Fidelity: approximate.

Stock latch samples u on the trigger rising edge; y_start and the no-sample-at-initialization rule are offline only.

## Niagara lowering

Stock kitControl types: NumericLatch.

Example archive: `examples/cdl_bogs/elementary/discrete_triggered_sampler.bog`.

LBNL replay cases: lbnl.discrete.triggered_sampler.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Discrete;
model PyBogDocs_Discrete_TriggeredSampler "Minimal snippet for docs"
  TriggeredSampler inst(u1=0);
end PyBogDocs_Discrete_TriggeredSampler;
```
