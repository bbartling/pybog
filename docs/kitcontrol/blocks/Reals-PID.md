---
title: Reals.PID
parent: kitControl block reference
nav_exclude: true
---

# Reals.PID

LBNL Buildings v14.0.0 reference: [Reals.PID](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Reals_PID.html).

Fidelity: approximate.

k/r, 60/Ti, reverseActing and yMin/yMax written; Td is not. Station-checked 2026-12-12 (Direct track, Reverse floor, limits). PI may commission; Td/PD/PID block.

## Niagara lowering

Stock kitControl types: LoopPoint.

Example archive: `examples/cdl_bogs/elementary/reals_pid.bog`.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Reals;
model PyBogDocs_Reals_PID "Minimal snippet for docs"
  PID inst(u1=0);
end PyBogDocs_Reals_PID;
```
