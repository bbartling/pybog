"""CDL front-end foundation: mapping, import, and offline simulation."""

from .cxf_importer import CxfImportError, cxf_to_cdl_document, import_cxf
from .export_policy import (
    CommissioningExportError,
    ExportDiagnostic,
    ExportPolicy,
    Fidelity,
)
from .importer import import_cdl_json
from .mapping import (
    CDL_ALIAS_MAPPINGS,
    CDL_KITCONTROL_MAPPINGS,
    CDL_V14_ELEMENTARY_CLASSES,
    CdlKitMapping,
    MappingKind,
    coverage_summary,
    lookup_cdl_mapping,
    unmapped_cdl_classes,
)
from .normalized_graph import dump_normalized_cdl_graph, graphs_equal, normalize_cdl_graph
from .simulator import SimulationGraph, graph_from_builder

__all__ = [
    "CommissioningExportError",
    "CxfImportError",
    "ExportDiagnostic",
    "ExportPolicy",
    "Fidelity",
    "CDL_ALIAS_MAPPINGS",
    "CDL_KITCONTROL_MAPPINGS",
    "CDL_V14_ELEMENTARY_CLASSES",
    "CdlKitMapping",
    "MappingKind",
    "SimulationGraph",
    "coverage_summary",
    "cxf_to_cdl_document",
    "dump_normalized_cdl_graph",
    "graph_from_builder",
    "import_cdl_json",
    "import_cxf",
    "graphs_equal",
    "normalize_cdl_graph",
    "lookup_cdl_mapping",
    "unmapped_cdl_classes",
]