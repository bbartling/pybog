---
title: Unsupported CDL classes
parent: kitControl block reference
nav_exclude: true
---

# Unsupported CDL classes

The importer refuses these v14 elementary classes for commissioning export.

| CDL class | Reason |
| --- | --- |
| Reals.MatrixMax | Matrix input u[nRow, nCol]; the importer has no two-dimensional ports. |
| Reals.MatrixMin | Matrix input u[nRow, nCol]; the importer has no two-dimensional ports. |
| Routing.BooleanVectorReplicator | Matrix output y[nout, nin]; the importer has no two-dimensional ports. |
| Routing.IntegerVectorReplicator | Matrix output y[nout, nin]; the importer has no two-dimensional ports. |
| Routing.RealVectorReplicator | Matrix output y[nout, nin]; the importer has no two-dimensional ports. |
