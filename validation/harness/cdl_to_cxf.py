"""Convert PyBog CDL-JSON validation documents to flat OCE CXF subjects."""

from __future__ import annotations

from typing import Any

_CONTEXT = {"@context": {"S231": "http://data.ashrae.org/S231#"}}


def _bid(case_id: str, *parts: str) -> str:
    return f"urn:pybog:validation#{case_id}." + ".".join(parts)


def boundary_output_id(case_id: str, signal: str) -> str:
    """Root-level OCE observable id (distinct from internal block connectors)."""
    compact = signal.replace(" ", "")
    return _bid(case_id, "out", compact.replace(".", "_"))


def output_urn(case_id: str, signal: str) -> str:
    """OCE vector `expect.output` id matching the subject boundary output."""
    return boundary_output_id(case_id, signal)


def interface_port_id(case_id: str, name: str) -> str:
    """Root-level CXF id for a CDL-JSON document input or output name."""
    return _bid(case_id, name)


_BOOL_OUTPUT_CLASSES = (
    ".Logical.",
    "Logical.Sources.Pulse",
    "Logical.Sources.SampleTrigger",
    "Logical.MultiAnd",
    "Logical.And",
    "Logical.Or",
    "Logical.Xor",
    "Logical.Not",
)
_REAL_COMPARE_OUTPUTS = (
    ".Reals.Greater",
    ".Reals.Less",
    ".Reals.Equal",
    ".Reals.NotEqual",
    ".Reals.GreaterEqual",
    ".Reals.LessEqual",
    ".Reals.Hysteresis",
)


_INTEGER_COMPARE_SUFFIXES = (
    ".Integers.Equal",
    ".Integers.Greater",
    ".Integers.GreaterEqual",
    ".Integers.Less",
    ".Integers.LessEqual",
)
_INTEGER_OUTPUT_SUFFIXES = (
    ".Integers.Abs",
    ".Integers.Add",
    ".Integers.AddParameter",
    ".Integers.Max",
    ".Integers.Min",
    ".Integers.Multiply",
    ".Integers.MultiSum",
    ".Integers.Product",
    ".Integers.Subtract",
    ".Integers.Switch",
    ".Integers.Sources.Constant",
    ".Conversions.RealToInteger",
    ".Conversions.BooleanToInteger",
)


def _is_bool_port(cdl_class: str, port: str, *, is_output: bool) -> bool:
    if "Logical.Timer" in cdl_class and port == "y":
        return False
    if is_output and port == "y" and (
        "Threshold" in cdl_class or cdl_class.endswith(_INTEGER_COMPARE_SUFFIXES)
    ):
        return True
    if (not is_output) and port == "u" and cdl_class.endswith(".Conversions.BooleanToInteger"):
        return True
    if (not is_output) and port == "u2" and cdl_class.endswith(".Integers.Switch"):
        return True
    if port in {"trigger", "clr"}:
        return True
    if (not is_output) and port == "u2" and cdl_class.endswith(".Reals.Switch"):
        return True
    if (not is_output) and port == "u" and ".Logical.Not" in cdl_class:
        return True
    if port.startswith("u") and "Logical" in cdl_class:
        if "MultiAnd" in cdl_class or "Logical" in cdl_class:
            return True
    if port == "yAftSup":
        return True
    if is_output:
        if any(token in cdl_class for token in _BOOL_OUTPUT_CLASSES):
            return True
        if any(cdl_class.endswith(suffix) for suffix in _REAL_COMPARE_OUTPUTS):
            return True
        if ".Reals.Greater" in cdl_class and port == "y":
            return True
        if cdl_class.endswith("TimeSuppression") and port in {"y", "yAftSup"}:
            return True
        if "GreaterThreshold" in cdl_class and port == "y":
            return True
        if ".Logical." in cdl_class and port == "y":
            return True
    return False


def _port_kind(cdl_class: str, port: str, *, is_output: bool) -> str:
    """CXF connector kind for a CDL port: ``boolean``, ``integer``, or ``real``."""
    if _is_bool_port(cdl_class, port, is_output=is_output):
        return "boolean"
    if is_output:
        return "integer" if cdl_class.endswith(_INTEGER_OUTPUT_SUFFIXES) else "real"
    if ".Integers." in cdl_class and port.startswith("u"):
        return "integer"
    if cdl_class.endswith(".Conversions.IntegerToReal") and port == "u":
        return "integer"
    return "real"


_KIND_TYPES = {
    ("boolean", False): ("S231:BooleanInput", "S231:Boolean"),
    ("boolean", True): ("S231:BooleanOutput", "S231:Boolean"),
    ("integer", False): ("S231:IntegerInput", "S231:Integer"),
    ("integer", True): ("S231:IntegerOutput", "S231:Integer"),
    ("real", False): ("S231:RealInput", "S231:Real"),
    ("real", True): ("S231:RealOutput", "S231:Real"),
}


_INTEGER_PARAM_NAMES = frozenset({"nin", "nIn", "nOut", "nSta", "n"})


def _integer_param(cdl_class: str, key: str) -> bool:
    if key in _INTEGER_PARAM_NAMES:
        return True
    if ".Integers." in cdl_class and key in {"k", "p", "t"}:
        return True
    return cdl_class.endswith(".Conversions.BooleanToInteger") and key in {
        "integerTrue",
        "integerFalse",
    }


def _iter_cxf_parameters(
    params: dict[str, Any],
    *,
    cdl_class: str,
) -> list[tuple[str, int | float | str, str]]:
    """Expand CDL parameters to OCE CXF nodes (flatten Real arrays as k_1, k_2, …)."""
    vector_k = "MultiSum" in cdl_class or "MultiAnd" in cdl_class
    out: list[tuple[str, int | float | str, str]] = []
    for key, val in params.items():
        if isinstance(val, list):
            elem_kind = "integer" if _integer_param(cdl_class, key) else "real"
            for idx, elem in enumerate(val, start=1):
                out.append((f"{key}_{idx}", elem, elem_kind))
        elif isinstance(val, dict):
            continue
        elif isinstance(val, bool):
            out.append((key, val, "boolean"))
        elif key == "k" and vector_k and isinstance(val, (int, float)) and not isinstance(val, bool):
            out.append(("k_1", val, "integer" if _integer_param(cdl_class, key) else "real"))
        elif _integer_param(cdl_class, key):
            out.append((key, int(val), "integer"))
        else:
            out.append((key, val, "real"))
    return out


def _param_value_node(val: int | float | str | bool, *, kind: str) -> dict[str, Any]:
    if kind == "integer":
        return {
            "@value": str(int(val)),
            "@type": "http://www.w3.org/2001/XMLSchema#integer",
        }
    if kind == "boolean":
        return {
            "@value": "true" if val else "false",
            "@type": "http://www.w3.org/2001/XMLSchema#boolean",
        }
    return {
        "@value": str(val),
        "@type": "http://www.w3.org/2001/XMLSchema#double",
    }



def _output_ports(cdl_class: str) -> list[tuple[str, str]]:
    """Named CDL outputs that OCE should observe (port, kind)."""
    if cdl_class.endswith("WetBulb_TDryBulPhi"):
        return [("TWetBul", "real")]
    if cdl_class.endswith("DewPoint_TDryBulPhi"):
        return [("TDewPoi", "real")]
    if cdl_class.endswith("SpecificEnthalpy_TDryBulPhi"):
        return [("h", "real")]
    if cdl_class.endswith("TimeSuppression"):
        return [("yAftSup", "boolean")]
    if "Logical.Timer" in cdl_class:
        return [("y", "real"), ("passed", "boolean")]
    return [("y", _port_kind(cdl_class, "y", is_output=True))]


def _source_connector_id(src: str, *, case_id: str, block_ids: set[str]) -> str:
    """Resolve a CDL-JSON connection source to a CXF node id."""
    if "." in src:
        s_comp, s_port = src.split(".", 1)
        return _bid(case_id, s_comp, s_port)
    if src in block_ids:
        return _bid(case_id, src, "y")
    return interface_port_id(case_id, src)


def cdl_document_to_cxf(document: dict[str, Any], *, case_id: str) -> dict[str, Any]:
    graph: list[dict[str, Any]] = []
    blocks = document.get("blocks", [])
    block_ids = {str(b["id"]) for b in blocks}
    root_node: dict[str, Any] = {
        "@id": _bid(case_id, "root"),
        "@type": "S231:Block",
        "S231:containsBlock": [{"@id": _bid(case_id, b["id"])} for b in blocks],
    }
    if document.get("name"):
        root_node["S231:label"] = str(document["name"])
    graph.append(root_node)

    incoming: dict[str, list[tuple[str, str]]] = {}
    for conn in document.get("connections", []):
        tgt = conn["to"]
        src = conn["from"]
        if "." not in tgt:
            continue
        comp, port = tgt.split(".", 1)
        incoming.setdefault(comp, []).append((port, src))

    for block in blocks:
        block_id = block["id"]
        cdl_class = block["class"]
        params = block.get("parameters") or {}
        node: dict[str, Any] = {
            "@id": _bid(case_id, block_id),
            "@type": f"http://example.org#{cdl_class}",
        }
        if params:
            node["S231:hasParameter"] = []
            for pname, pval, pkind in _iter_cxf_parameters(params, cdl_class=cdl_class):
                pid = _bid(case_id, block_id, pname)
                node["S231:hasParameter"].append({"@id": pid})
                graph.append(
                    {
                        "@id": pid,
                        "S231:value": _param_value_node(pval, kind=pkind),
                    }
                )
        out_ports = _output_ports(cdl_class)
        output_refs = []
        for port, out_kind in out_ports:
            pid = _bid(case_id, block_id, port)
            output_refs.append({"@id": pid})
            out_type, out_dtype = _KIND_TYPES[(out_kind, True)]
            graph.append(
                {
                    "@id": pid,
                    "@type": out_type,
                    "S231:isOfDataType": {"@id": out_dtype},
                }
            )
        node["S231:hasOutput"] = output_refs[0] if len(output_refs) == 1 else output_refs
        if incoming.get(block_id):
            node["S231:hasInput"] = []
            for port, src in incoming[block_id]:
                pin = _bid(case_id, block_id, port)
                node["S231:hasInput"].append({"@id": pin})
                in_type, in_dtype = _KIND_TYPES[
                    (_port_kind(cdl_class, port, is_output=False), False)
                ]
                pin_node: dict[str, Any] = {
                    "@id": pin,
                    "@type": in_type,
                    "S231:isOfDataType": {"@id": in_dtype},
                }
                target = _source_connector_id(src, case_id=case_id, block_ids=block_ids)
                pin_node["S231:isConnectedTo"] = {"@id": target}
                graph.append(pin_node)
        graph.append(node)


    _attach_document_interface(
        graph,
        document=document,
        case_id=case_id,
        block_ids=block_ids,
    )
    return {**_CONTEXT, "@graph": graph}



def _attach_document_interface(
    graph: list[dict[str, Any]],
    *,
    document: dict[str, Any],
    case_id: str,
    block_ids: set[str],
) -> None:
    """Expose CDL-JSON document inputs/outputs as root CXF ports."""
    input_types = {
        str(entry["name"]): str(entry.get("type", "real"))
        for entry in document.get("inputs") or []
    }
    output_types = {
        str(entry["name"]): str(entry.get("type", "real"))
        for entry in document.get("outputs") or []
    }
    if not input_types and not output_types:
        return
    root_id = _bid(case_id, "root")
    root = next(n for n in graph if n.get("@id") == root_id)
    existing = {n.get("@id") for n in graph if "@id" in n}
    by_id = {n["@id"]: n for n in graph if "@id" in n}

    used_inputs: list[dict[str, str]] = []
    used_outputs: list[dict[str, str]] = []
    seen_in: set[str] = set()
    seen_out: set[str] = set()
    for conn in document.get("connections") or []:
        src = conn["from"]
        tgt = conn["to"]
        src_bare = src if "." not in src else src.split(".", 1)[0]
        if src_bare in input_types and "." not in src:
            pid = interface_port_id(case_id, src_bare)
            if pid not in seen_in:
                seen_in.add(pid)
                if pid not in existing:
                    kind = input_types[src_bare]
                    ptype = "S231:BooleanInput" if kind == "boolean" else "S231:RealInput"
                    dtype = "S231:Boolean" if kind == "boolean" else "S231:Real"
                    node = {
                        "@id": pid,
                        "@type": ptype,
                        "S231:isOfDataType": {"@id": dtype},
                    }
                    entry_default = next(
                        (
                            e.get("default")
                            for e in document.get("inputs") or []
                            if str(e.get("name")) == src_bare
                        ),
                        None,
                    )
                    if entry_default is not None:
                        node["S231:defaultValue"] = entry_default
                    graph.append(node)
                    by_id[pid] = node
                    existing.add(pid)
                used_inputs.append({"@id": pid})
        if "." not in tgt and tgt in output_types:
            pid = interface_port_id(case_id, tgt)
            if pid not in seen_out:
                seen_out.add(pid)
                kind = output_types[tgt]
                ptype = "S231:BooleanOutput" if kind == "boolean" else "S231:RealOutput"
                dtype = "S231:Boolean" if kind == "boolean" else "S231:Real"
                if pid not in existing:
                    node = {
                        "@id": pid,
                        "@type": ptype,
                        "S231:isOfDataType": {"@id": dtype},
                    }
                    graph.append(node)
                    by_id[pid] = node
                    existing.add(pid)
                src_id = _source_connector_id(src, case_id=case_id, block_ids=block_ids)
                internal = by_id.get(src_id)
                if internal is not None and "S231:isConnectedTo" not in internal:
                    internal["S231:isConnectedTo"] = {"@id": pid}
                used_outputs.append({"@id": pid})
    if used_inputs:
        root["S231:hasInput"] = used_inputs
    if used_outputs:
        root["S231:hasOutput"] = used_outputs


def expose_outputs(
    cxf: dict[str, Any],
    *,
    signals: list[str],
    case_id: str,
    output_aliases: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Attach root-level outputs so OCE verify can observe internal block ports."""
    graph = list(cxf["@graph"])
    by_id = {n["@id"]: n for n in graph if "@id" in n}
    root_id = _bid(case_id, "root")
    root = next(n for n in graph if n.get("@id") == root_id)
    outs = []
    aliases = output_aliases or {}
    for signal in signals:
        compact = signal.replace(" ", "")
        if "." not in compact:
            continue
        block_id, port = compact.split(".", 1)
        target = aliases.get(compact, aliases.get(signal))
        if target and "." in target:
            block_id, port = target.split(".", 1)
        internal_id = _bid(case_id, block_id, port)
        boundary_id = boundary_output_id(case_id, signal)
        internal = by_id.get(internal_id)
        if internal is None:
            continue
        dtype = internal.get("S231:isOfDataType", {"@id": "S231:Real"})
        out_type = internal.get("@type", "S231:RealOutput")
        if "S231:isConnectedTo" not in internal:
            internal["S231:isConnectedTo"] = {"@id": boundary_id}
        graph.append(
            {
                "@id": boundary_id,
                "@type": out_type,
                "S231:isOfDataType": dtype,
            }
        )
        outs.append({"@id": boundary_id})
    if outs:
        root["S231:hasOutput"] = outs
    return {**_CONTEXT, "@graph": graph}