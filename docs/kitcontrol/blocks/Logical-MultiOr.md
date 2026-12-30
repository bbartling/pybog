---
title: Logical.MultiOr
parent: kitControl block reference
nav_exclude: true
---

# Logical.MultiOr

LBNL Buildings v14.0.0 reference: [Logical.MultiOr](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Logical_MultiOr.html).

Fidelity: approximate.

Chained OR for vector inputs u1..uN (cdl.compose.install_multi_or).

## Niagara lowering

Stock kitControl types: Or.

Example archive: `examples/cdl_bogs/elementary/logical_multi_or.bog`.

LBNL replay cases: lbnl.logical.multi_or.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Logical;
model PyBogDocs_Logical_MultiOr "Minimal snippet for docs"
  MultiOr inst(u1=0);
end PyBogDocs_Logical_MultiOr;
```
