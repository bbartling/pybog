---
title: Reals.Line
parent: kitControl block reference
nav_exclude: true
---

# Reals.Line

LBNL Buildings v14.0.0 reference: [Reals.Line](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_Line.html).

Fidelity: approximate.

CDL Line inputs x1/f1/x2/f2 map to Reset inputLowLimit/outputLowLimit/inputHighLimit/outputHighLimit; Reset needs x1 < x2 and always clamps (limitBelow/limitAbove=true).

## Niagara lowering

Stock kitControl types: Reset.

Example archive: `examples/cdl_bogs/elementary/reals_line.bog`.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals;
model PyBogDocs_Reals_Line "Minimal snippet for docs"
  Line inst(u1=0);
end PyBogDocs_Reals_Line;
```
