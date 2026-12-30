---
title: Integers.AddParameter
parent: kitControl block reference
nav_exclude: true
---

# Integers.AddParameter

LBNL Buildings v14.0.0 reference: [Integers.AddParameter](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Integers_AddParameter.html).

Fidelity: approximate.

Add with a NumericConst parameter.

## Niagara lowering

Stock kitControl types: Add, NumericConst.

Example archive: `examples/cdl_bogs/elementary/integers_add_parameter.bog`.

LBNL replay cases: lbnl.integers.add_parameter.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Integers;
model PyBogDocs_Integers_AddParameter "Minimal snippet for docs"
  AddParameter inst(u1=0);
end PyBogDocs_Integers_AddParameter;
```
