---
title: Logical.Pre
parent: kitControl block reference
nav_exclude: true
---

# Logical.Pre

LBNL Buildings v14.0.0 reference: [Logical.Pre](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Logical_Pre.html).

Fidelity: approximate.

BooleanDelay with no On or Off Delay; pre_u_start is not exported.

## Niagara lowering

Stock kitControl types: BooleanDelay.

Example archive: `examples/cdl_bogs/official/AHUs_SingleZone_VAV_Controller.bog`.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Logical;
model PyBogDocs_Logical_Pre "Minimal snippet for docs"
  Pre inst;
end PyBogDocs_Logical_Pre;
```
