"""Replay LBNL validation CXF subjects through `oce verify`."""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from bog_builder.cdl import import_cdl_json

from .cdl_to_cxf import (
    _is_bool_port,
    cdl_document_to_cxf,
    expose_outputs,
    output_urn,
)
from .oce_errors import format_oce_error
from .reference import parse_reference, ref_key


def _block_class(document: dict[str, Any], block_id: str) -> str | None:
    for block in document.get("blocks", []):
        if block.get("id") == block_id:
            return str(block.get("class"))
    return None


def _signal_is_boolean(document: dict[str, Any], signal: str) -> bool:
    compact = signal.replace(" ", "")
    if "." not in compact:
        return False
    block_id, port = compact.split(".", 1)
    cdl_class = _block_class(document, block_id)
    if not cdl_class:
        return False
    return _is_bool_port(cdl_class, port, is_output=True)


def _vectors_from_reference(
    *,
    case_id: str,
    document: dict[str, Any],
    reference: Path,
    signals: list[str],
    dt: float,
    tol: float,
) -> dict:
    ref = parse_reference(reference)
    t0, t1 = ref["time"][0], ref["time"][-1]
    n = max(len(ref[ref_key(s)]) for s in signals)
    # Match Dymola output grid (same as pybog_lbnl), not the integrator step `dt`.
    step_s = (t1 - t0) / max(1, n - 1)
    expects: list[dict] = []
    for signal in signals:
        series = ref[ref_key(signal)]
        output_id = output_urn(case_id, signal)
        if _signal_is_boolean(document, signal):
            for i in range(n):
                t = t0 + i * step_s
                val = series[min(i, len(series) - 1)]
                if isinstance(val, bool):
                    bval = val
                else:
                    bval = float(val) >= 0.5
                expects.append(
                    {
                        "output": output_id,
                        "from_s": t,
                        "to_s": t,
                        "equals": bval,
                    }
                )
            continue
        steps = [
            {
                "t": t0 + i * step_s,
                "value": series[min(i, len(series) - 1)],
            }
            for i in range(n)
        ]
        expects.append(
            {
                "output": output_id,
                "from_s": t0,
                "to_s": t1,
                "within": {"atoly": tol, "atolx": step_s},
                "of": steps,
            }
        )
    doc: dict[str, Any] = {
        "schema": "oce/vectors/v1",
        "clock": {"step_s": step_s, "horizon_s": t1},
        "scenarios": [
            {
                "name": "lbnl_reference_trace",
                "inputs": {},
                "expect": expects,
            }
        ],
    }
    if tol > 0 and any(not _signal_is_boolean(document, s) for s in signals):
        doc["envelope"] = "funnel"
    return doc


def run_oce_lbnl(
    *,
    case_id: str,
    cdl_path: Path,
    reference: Path,
    signals: list[str],
    dt: float,
    tol: float,
    oce_bin: Path,
) -> tuple[str, str]:
    document = json.loads(cdl_path.read_text(encoding="utf-8"))
    import_cdl_json(document)
    cxf = expose_outputs(
        cdl_document_to_cxf(document, case_id=case_id),
        signals=signals,
        case_id=case_id,
    )
    vectors = _vectors_from_reference(
        case_id=case_id,
        document=document,
        reference=reference,
        signals=signals,
        dt=dt,
        tol=tol,
    )
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        subject = tmp_path / "subject.cxf.json"
        vec_path = tmp_path / "vectors.json"
        subject.write_text(json.dumps(cxf), encoding="utf-8")
        vec_path.write_text(json.dumps(vectors), encoding="utf-8")
        proc = subprocess.run(
            [str(oce_bin), "verify", str(vec_path), "--subject", str(subject)],
            capture_output=True,
            text=True,
            check=False,
        )
    if proc.returncode == 2:
        return "error", format_oce_error(proc.stdout, proc.stderr)
    try:
        report = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return "error", format_oce_error(proc.stdout, proc.stderr)
    body = report.get("body", report)
    scenarios = body.get("scenarios", [])
    failed = sum(int(s.get("failures_total", 0)) for s in scenarios)
    passed = sum(int(s.get("instants", {}).get("passed", 0)) for s in scenarios)
    total = sum(int(s.get("instants", {}).get("checked", 0)) for s in scenarios)
    ok = report.get("ok", proc.returncode == 0)
    if ok and failed == 0:
        return "pass", f"{passed}/{total} instants"
    return "fail", f"verify failures_total={failed} ({passed}/{total} passed)"