---
title: Routing.BooleanExtractor
parent: kitControl block reference
nav_exclude: true
---

# Routing.BooleanExtractor

LBNL Buildings v14.0.0 reference: [Routing.BooleanExtractor](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Routing_BooleanExtractor.html).

Fidelity: approximate.

index clamped to 1..nin with Maximum/Minimum, then BooleanSelect select; at most 10 inputs. Select numbering (1 = inA) station-checked 2026-12-12 (wb-punchlist-w-booleanselect).

## Niagara lowering

Stock kitControl types: BooleanSelect, Maximum, Minimum, NumericConst.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Routing;
model PyBogDocs_Routing_BooleanExtractor "Minimal snippet for docs"
  BooleanExtractor inst;
end PyBogDocs_Routing_BooleanExtractor;
```
