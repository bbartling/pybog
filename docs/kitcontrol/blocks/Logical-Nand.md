---
title: Logical.Nand
parent: kitControl block reference
nav_exclude: true
---

# Logical.Nand

LBNL Buildings v14.0.0 reference: [Logical.Nand](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Logical_Nand.html).

Fidelity: approximate.

And + Not composition.

## Niagara lowering

Stock kitControl types: And, Not.

Example archive: `examples/cdl_bogs/elementary/logical_nand.bog`.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Logical;
model PyBogDocs_Logical_Nand "Minimal snippet for docs"
  Nand inst(u1=0);
end PyBogDocs_Logical_Nand;
```
