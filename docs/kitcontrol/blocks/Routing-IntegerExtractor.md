---
title: Routing.IntegerExtractor
parent: kitControl block reference
nav_exclude: true
---

# Routing.IntegerExtractor

LBNL Buildings v14.0.0 reference: [Routing.IntegerExtractor](https://simulationresearch.lbl.gov/modelica/releases/v14.0.0/help/Buildings_Controls_OBC_CDL_Routing_IntegerExtractor.html).

Fidelity: approximate.

index clamped to 1..nin with Maximum/Minimum (CDL takes the nearest valid element), then NumericSelect select (1 = inA); at most 10 inputs. Select numbering follows playgrounds/numeric_select.py.

## Niagara lowering

Stock kitControl types: Maximum, Minimum, NumericConst, NumericSelect.

Example archive: `examples/cdl_bogs/official/Plants_Chillers_Pumps_CondenserWater_Controller.bog`.

## Modelica snippet

```modelica
within Buildings.Controls.OBC.CDL.Routing;
model PyBogDocs_Routing_IntegerExtractor "Minimal snippet for docs"
  IntegerExtractor inst;
end PyBogDocs_Routing_IntegerExtractor;
```
