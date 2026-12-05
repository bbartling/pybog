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
TIME_SUPPRESSION = "Buildings.Controls.OBC.ASHRAE.G36.Generic.TimeSuppression"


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
    return expand_time_suppression(doc)

def expand_time_suppression(document: dict[str, Any]) -> dict[str, Any]:
    """Replace official G36 TimeSuppression composites with elementary CDL."""
    doc = copy.deepcopy(document)
    blocks = list(doc.get("blocks") or [])
    conns = [dict(c) for c in (doc.get("connections") or [])]
    used_ids = {str(block["id"]) for block in blocks}
    aliases: dict[str, str] = dict(doc.get("output_aliases") or {})
    new_blocks: list[dict[str, Any]] = []
    changed = False

    for block in blocks:
        cls = str(block.get("class", ""))
        if cls != TIME_SUPPRESSION:
            new_blocks.append(block)
            continue
        changed = True
        block_id = str(block["id"])
        params = dict(block.get("parameters") or {})
        cha_rat = params.get("chaRat", 540)
        dt_hys = params.get("dTHys", 0.25)
        max_tim = params.get("maxTim", 1800)
        sample_period = params.get("samplePeriod", 120)
        prefix = f"{block_id}__"

        def nid(suffix: str, used_ids=used_ids, prefix=prefix) -> str:
            return _fresh_id(prefix + suffix, used_ids)

        ids = {name: nid(name) for name in (
            "samSet", "uniDel", "sub1", "con1", "conClr", "truDel", "conZer", "swi", "abs1",
            "greThr", "lat", "edg", "tim", "triSam", "triSam1", "temDif", "abs2",
            "gai", "maxSupTim", "supTim", "pasSup", "lat1", "con5", "pasSupTim",
        )}
        cdl = "Buildings.Controls.OBC.CDL"
        new_blocks.extend(
            [
                {"id": ids["samSet"], "class": f"{cdl}.Discrete.Sampler", "parameters": {"samplePeriod": sample_period}},
                {"id": ids["uniDel"], "class": f"{cdl}.Discrete.UnitDelay", "parameters": {"samplePeriod": sample_period}},
                {"id": ids["sub1"], "class": f"{cdl}.Reals.Subtract"},
                {"id": ids["con1"], "class": f"{cdl}.Logical.Sources.Constant", "parameters": {"k": True}},
                {"id": ids["conClr"], "class": f"{cdl}.Logical.Sources.Constant", "parameters": {"k": False}},
                {"id": ids["truDel"], "class": f"{cdl}.Logical.TrueDelay", "parameters": {"delayOnInit": True, "delayTime": sample_period}},
                {"id": ids["conZer"], "class": f"{cdl}.Reals.Sources.Constant", "parameters": {"k": 0}},
                {"id": ids["swi"], "class": f"{cdl}.Reals.Switch"},
                {"id": ids["abs1"], "class": f"{cdl}.Reals.Abs"},
                {"id": ids["greThr"], "class": f"{cdl}.Reals.GreaterThreshold", "parameters": {"h": 0.5 * float(dt_hys), "t": dt_hys}},
                {"id": ids["lat"], "class": f"{cdl}.Logical.Latch"},
                {"id": ids["edg"], "class": f"{cdl}.Logical.Edge"},
                {"id": ids["tim"], "class": f"{cdl}.Logical.Timer"},
                {"id": ids["triSam"], "class": f"{cdl}.Discrete.TriggeredSampler"},
                {"id": ids["triSam1"], "class": f"{cdl}.Discrete.TriggeredSampler"},
                {"id": ids["temDif"], "class": f"{cdl}.Reals.Subtract"},
                {"id": ids["abs2"], "class": f"{cdl}.Reals.Abs"},
                {"id": ids["gai"], "class": f"{cdl}.Reals.MultiplyByParameter", "parameters": {"k": cha_rat}},
                {"id": ids["maxSupTim"], "class": f"{cdl}.Reals.Sources.Constant", "parameters": {"k": max_tim}},
                {"id": ids["supTim"], "class": f"{cdl}.Reals.Min"},
                {"id": ids["pasSup"], "class": f"{cdl}.Reals.Greater"},
                {"id": ids["lat1"], "class": f"{cdl}.Logical.Latch"},
                {"id": ids["con5"], "class": f"{cdl}.Logical.Sources.Constant", "parameters": {"k": True}},
                {"id": ids["pasSupTim"], "class": f"{cdl}.Logical.Switch"},
            ]
        )
        conns.extend(
            [
                {"from": f"{ids['samSet']}.y", "to": f"{ids['uniDel']}.u"},
                {"from": f"{ids['samSet']}.y", "to": f"{ids['sub1']}.u1"},
                {"from": f"{ids['uniDel']}.y", "to": f"{ids['sub1']}.u2"},
                {"from": f"{ids['con1']}.y", "to": f"{ids['truDel']}.u"},
                {"from": f"{ids['sub1']}.y", "to": f"{ids['swi']}.u1"},
                {"from": f"{ids['truDel']}.y", "to": f"{ids['swi']}.u2"},
                {"from": f"{ids['conZer']}.y", "to": f"{ids['swi']}.u3"},
                {"from": f"{ids['swi']}.y", "to": f"{ids['abs1']}.u"},
                {"from": f"{ids['abs1']}.y", "to": f"{ids['greThr']}.u"},
                {"from": f"{ids['greThr']}.y", "to": f"{ids['lat']}.u"},
                {"from": f"{ids['conClr']}.y", "to": f"{ids['lat']}.clr"},
                {"from": f"{ids['lat']}.y", "to": f"{ids['edg']}.u"},
                {"from": f"{ids['lat']}.y", "to": f"{ids['tim']}.u"},
                {"from": f"{ids['edg']}.y", "to": f"{ids['triSam']}.trigger"},
                {"from": f"{ids['edg']}.y", "to": f"{ids['triSam1']}.trigger"},
                {"from": f"{ids['triSam']}.y", "to": f"{ids['temDif']}.u1"},
                {"from": f"{ids['triSam1']}.y", "to": f"{ids['temDif']}.u2"},
                {"from": f"{ids['temDif']}.y", "to": f"{ids['abs2']}.u"},
                {"from": f"{ids['abs2']}.y", "to": f"{ids['gai']}.u"},
                {"from": f"{ids['gai']}.y", "to": f"{ids['supTim']}.u1"},
                {"from": f"{ids['maxSupTim']}.y", "to": f"{ids['supTim']}.u2"},
                {"from": f"{ids['tim']}.y", "to": f"{ids['pasSup']}.u1"},
                {"from": f"{ids['supTim']}.y", "to": f"{ids['pasSup']}.u2"},
                {"from": f"{ids['pasSup']}.y", "to": f"{ids['lat1']}.u"},
                {"from": f"{ids['edg']}.y", "to": f"{ids['lat1']}.clr"},
                {"from": f"{ids['lat1']}.y", "to": f"{ids['pasSupTim']}.u1"},
                {"from": f"{ids['lat']}.y", "to": f"{ids['pasSupTim']}.u2"},
                {"from": f"{ids['con5']}.y", "to": f"{ids['pasSupTim']}.u3"},
            ]
        )
        aliases[f"{block_id}.yAftSup"] = f"{ids['pasSupTim']}.y"
        aliases[f"{block_id}.y"] = f"{ids['pasSupTim']}.y"
        rewritten = []
        for conn in conns:
            src = conn["from"]
            tgt = conn["to"]
            if src in {block_id, f"{block_id}.y", f"{block_id}.yAftSup"}:
                src = f"{ids['pasSupTim']}.y"
            if tgt == f"{block_id}.TSet":
                rewritten.append({"from": src, "to": f"{ids['samSet']}.u"})
                rewritten.append({"from": src, "to": f"{ids['triSam']}.u"})
                continue
            if tgt == f"{block_id}.TZon":
                rewritten.append({"from": src, "to": f"{ids['triSam1']}.u"})
                continue
            if tgt in {block_id, f"{block_id}.y", f"{block_id}.yAftSup"}:
                tgt = f"{ids['pasSupTim']}.y"
            rewritten.append({"from": src, "to": tgt})
        conns = rewritten

    doc["blocks"] = new_blocks
    doc["connections"] = conns
    if changed or aliases:
        doc["output_aliases"] = aliases
    return doc
