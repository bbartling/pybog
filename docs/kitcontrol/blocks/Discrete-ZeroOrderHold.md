---
title: Discrete.ZeroOrderHold
parent: kitControl block reference
nav_exclude: true
---

# Discrete.ZeroOrderHold

LBNL Buildings v14.0.0 reference: [Discrete.ZeroOrderHold](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Discrete_ZeroOrderHold.html).

Fidelity: approximate.

Same SampleTrigger + NumericLatch composition as Discrete.Sampler (#88).

## Niagara lowering

Stock kitControl types: MultiVibrator, NumericLatch, OneShot.

Example archive: `examples/cdl_bogs/elementary/discrete_zero_order_hold.bog`.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Discrete;
model PyBogDocs_Discrete_ZeroOrderHold "Minimal snippet for docs"
  ZeroOrderHold inst(u1=0);
end PyBogDocs_Discrete_ZeroOrderHold;
```
