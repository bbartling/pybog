---
title: Logical.MultiAnd
parent: kitControl block reference
nav_exclude: true
---

# Logical.MultiAnd

LBNL Buildings v14.0.0 reference: [Logical.MultiAnd](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Logical_MultiAnd.html).

Fidelity: approximate.

Chained AND for vector inputs u1..uN (cdl.compose.install_multi_and).

## Niagara lowering

Stock kitControl types: And.

Example archive: `examples/cdl_bogs/official/Plants_Chillers_Generic_PlantEnable_Enable.bog`.

LBNL replay cases: lbnl.logical.multi_and.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Logical;
model PyBogDocs_Logical_MultiAnd "Minimal snippet for docs"
  MultiAnd inst;
end PyBogDocs_Logical_MultiAnd;
```
