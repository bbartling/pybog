"""S6 Niagara exportability: kitControl mapping tiers and commissioning policy."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from bog_builder.cdl import CommissioningExportError, cxf_to_cdl_document, import_cdl_json
from bog_builder.cdl.export_policy import blocking
from bog_builder.cdl.mapping import MappingKind, lookup_cdl_mapping


def _tier_for_class(cdl_class: str) -> str:
    row = lookup_cdl_mapping(cdl_class)
    if row is None or not row.supported:
        return "unsupported"
    if row.offline_only:
        return "offline_only"
    if row.kind == MappingKind.EXACT:
        return "exact"
    return "approximate"


def analyze_cxf(cxf: Path) -> dict[str, Any]:
    document = cxf_to_cdl_document(cxf)
    blocks = document.get("blocks") or []
    by_tier: dict[str, int] = {
        "exact": 0,
        "approximate": 0,
        "offline_only": 0,
        "unsupported": 0,
    }
    classes_used: dict[str, int] = {}
    offline_classes: list[str] = []
    for block in blocks:
        cls = block.get("class", "")
        classes_used[cls] = classes_used.get(cls, 0) + 1
        tier = _tier_for_class(cls)
        by_tier[tier] = by_tier.get(tier, 0) + 1
        if tier == "offline_only" and cls not in offline_classes:
            offline_classes.append(cls)
    commissioning_ok = False
    blocking_msgs: list[str] = []
    diagnostics: list[dict[str, Any]] = []
    try:
        builder = import_cdl_json(document, policy="commissioning")
        commissioning_ok = True
        diagnostics = [d.as_dict() for d in builder.export_diagnostics]
        blocking_msgs = [str(x) for x in blocking(builder.export_diagnostics)]
    except CommissioningExportError as exc:
        diagnostics = [d.as_dict() for d in exc.all_diagnostics or exc.diagnostics]
        blocking_msgs = [str(x) for x in exc.diagnostics]
    except (KeyError, TypeError, ValueError) as exc:
        blocking_msgs = [str(exc)]
    return {
        "commissioning_ok": commissioning_ok,
        "block_instances": len(blocks),
        "mapping_tiers": by_tier,
        "cdl_classes": classes_used,
        "offline_only_classes": offline_classes,
        "blocking_findings": blocking_msgs,
        "diagnostics": diagnostics,
    }


def analyze_cxf_json(cxf: Path) -> str:
    return json.dumps(analyze_cxf(cxf), indent=2)