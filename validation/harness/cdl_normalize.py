"""Normalize example CDL-JSON so official OCE / obc CDL factories can run it."""

from __future__ import annotations

import copy
from typing import Any

TRIM_AND_RESPOND = "Buildings.Controls.OBC.CDL.Reals.G36.TrimAndRespond"
TRIM_AND_RESPOND_REASON = (
    "Unofficial Buildings.Controls.OBC.CDL.Reals.G36.TrimAndRespond is not in the "
    "OCE catalog or official CDL; official TrimAndRespond lives under "
    "Buildings.Controls.OBC.ASHRAE.G36.Generic with different parameters and ports."
)

CLASS_ALIASES = {
    "Buildings.Controls.OBC.CDL.Reals.Division": (
        "Buildings.Controls.OBC.CDL.Reals.Divide"
    ),
    "Buildings.Controls.OBC.CDL.Reals.Gain": (
        "Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter"
    ),
}

GREATER_EQUAL = "Buildings.Controls.OBC.CDL.Reals.GreaterEqual"
LINE = "Buildings.Controls.OBC.CDL.Reals.Line"
CONSTANT = "Buildings.Controls.OBC.CDL.Reals.Sources.Constant"
LESS = "Buildings.Controls.OBC.CDL.Reals.Less"
LOGICAL_NOT = "Buildings.Controls.OBC.CDL.Logical.Not"
LINE_PORTS = ("x1", "x2", "f1", "f2")


def _fresh_id(base: str, used: set[str]) -> str:
    """Return base, or a suffixed id, that is not already in used."""
    if base not in used:
        used.add(base)
        return base
    index = 2
    while f"{base}__{index}" in used:
        index += 1
    ident = f"{base}__{index}"
    used.add(ident)
    return ident



def unsupported_engine_reason(document: dict[str, Any]) -> str | None:
    """Return a reason if OCE/obc cannot officially run this document, else None."""
    for block in document.get("blocks") or []:
        cls = str(block.get("class", ""))
        if cls == TRIM_AND_RESPOND or cls.endswith(".TrimAndRespond"):
            return TRIM_AND_RESPOND_REASON
    return None


def _rewrite_endpoint(endpoint: str, rewrites: dict[str, str]) -> str:
    if endpoint in rewrites:
        return rewrites[endpoint]
    if "." in endpoint:
        comp, port = endpoint.split(".", 1)
        new_comp = rewrites.get(comp, comp)
        new_port_key = f"{comp}.{port}"
        if new_port_key in rewrites:
            return rewrites[new_port_key]
        if new_comp != comp:
            return f"{new_comp}.{port}"
    return endpoint


def normalize_cdl_document(document: dict[str, Any]) -> dict[str, Any]:
    """Return a copy using official CDL class names and wiring.

    - Reals.Division -> Reals.Divide
    - Reals.Gain -> Reals.MultiplyByParameter
    - Reals.GreaterEqual -> Not(Less) (Reals.GreaterEqual is not in official CDL)
    - Reals.Line parameters x1/x2/f1/f2 promoted to Constant blocks on those ports
    """
    doc = copy.deepcopy(document)
    blocks_out: list[dict[str, Any]] = []
    conns = [dict(c) for c in (doc.get("connections") or [])]
    rewrites: dict[str, str] = {}
    used_ids = {str(block["id"]) for block in (doc.get("blocks") or [])}

    for block in doc.get("blocks") or []:
        block = dict(block)
        cls = CLASS_ALIASES.get(block["class"], block["class"])
        block["class"] = cls
        params = dict(block.get("parameters") or {})

        if cls == LINE:
            for pname in LINE_PORTS:
                if pname not in params:
                    continue
                const_id = _fresh_id(f"{block['id']}__{pname}", used_ids)
                blocks_out.append(
                    {
                        "id": const_id,
                        "class": CONSTANT,
                        "parameters": {"k": params.pop(pname)},
                    }
                )
                conns.append({"from": const_id, "to": f"{block['id']}.{pname}"})
            block["parameters"] = params
            blocks_out.append(block)
            continue

        if cls == GREATER_EQUAL:
            lt_id = _fresh_id(f"{block['id']}__lt", used_ids)
            not_id = _fresh_id(f"{block['id']}__not", used_ids)
            blocks_out.append({"id": lt_id, "class": LESS})
            blocks_out.append({"id": not_id, "class": LOGICAL_NOT})
            rewrites[block["id"]] = not_id
            rewrites[f"{block['id']}.y"] = f"{not_id}.y"
            rewrites[f"{block['id']}.u1"] = f"{lt_id}.u1"
            rewrites[f"{block['id']}.u2"] = f"{lt_id}.u2"
            conns.append({"from": lt_id, "to": f"{not_id}.u"})
            continue

        block["parameters"] = params
        blocks_out.append(block)

    new_conns = []
    for conn in conns:
        new_conns.append(
            {
                "from": _rewrite_endpoint(conn["from"], rewrites),
                "to": _rewrite_endpoint(conn["to"], rewrites),
            }
        )
    doc["blocks"] = blocks_out
    doc["connections"] = new_conns
    return doc