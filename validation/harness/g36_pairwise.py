"""Pairwise cross-engine replay for CDL-JSON import cases (no Dymola reference)."""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.timed_simulator import timed_graph_from_builder

from .cdl_normalize import normalize_cdl_document, unsupported_engine_reason
from .cdl_to_cxf import cdl_document_to_cxf, interface_port_id
from .oce_errors import format_oce_error

VALIDATION_ROOT = Path(__file__).resolve().parent.parent

# Documented pairwise tolerance (same shape as LBNL replay, both sides).
# abs(a - b) <= tol * max(1.0, abs(a), abs(b)); booleans compared exactly.
DEFAULT_TOL = 0.001
SENTINEL_REAL = 1.23456789e20

SampleTrace = dict[str, Any]


def values_agree(left: Any, right: Any, tol: float) -> tuple[bool, float]:
    """Return (ok, abs_error) for a pairwise comparison at one instant."""
    if left is None or right is None:
        return False, 1.0
    if isinstance(left, bool) or isinstance(right, bool):
        if not isinstance(left, bool) or not isinstance(right, bool):
            return False, 1.0
        ok = left is right
        return ok, 0.0 if ok else 1.0
    fa = float(left)
    fb = float(right)
    err = abs(fa - fb)
    return err <= tol * max(1.0, abs(fa), abs(fb)), err


def case_stem(case: dict[str, Any]) -> str:
    case_id = str(case["id"])
    if case_id.startswith("g36.import."):
        return case_id[len("g36.import.") :]
    return Path(case.get("cdl_document", case_id)).stem


def fixture_path(case: dict[str, Any]) -> Path:
    if case.get("fixture"):
        rel = Path(case["fixture"])
        return rel if rel.is_absolute() else VALIDATION_ROOT / rel
    return VALIDATION_ROOT / "fixtures" / "g36" / f"{case_stem(case)}.json"


def _case_document_path(rel: str) -> Path:
    path = Path(rel)
    if path.is_absolute():
        return path
    if rel.startswith("examples/"):
        return (VALIDATION_ROOT.parent / rel).resolve()
    return (VALIDATION_ROOT / rel).resolve()


def load_document(case: dict[str, Any]) -> dict[str, Any]:
    return json.loads(_case_document_path(case["cdl_document"]).read_text(encoding="utf-8"))


def load_fixture(case: dict[str, Any], document: dict[str, Any]) -> dict[str, Any]:
    path = fixture_path(case)
    if not path.is_file():
        raise FileNotFoundError(f"G36 fixture missing: {path}")
    fixture = json.loads(path.read_text(encoding="utf-8"))
    defaults = {
        entry["name"]: entry["default"]
        for entry in document.get("inputs") or []
        if "default" in entry
    }
    outputs = [entry["name"] for entry in document.get("outputs") or []]
    fixture.setdefault("outputs", outputs)
    fixture.setdefault("dt", 1.0)
    samples = []
    for index, raw in enumerate(fixture.get("samples") or []):
        inputs = dict(defaults)
        inputs.update(raw.get("inputs") or {})
        samples.append({"t": float(raw.get("t", index)), "inputs": inputs})
    if not samples:
        samples = [{"t": 0.0, "inputs": dict(defaults)}]
    fixture["samples"] = samples
    return fixture


def run_pybog_traces(
    document: dict[str, Any], fixture: dict[str, Any]
) -> list[SampleTrace]:
    builder = import_cdl_json(document)
    graph = timed_graph_from_builder(builder)
    samples = fixture["samples"]
    outputs = list(fixture["outputs"])
    dt_default = float(fixture.get("dt", 1.0))
    t0 = samples[0]["t"] if samples else 0.0
    graph.reset(t0)
    traces: list[SampleTrace] = []
    for sample in samples:
        target = float(sample["t"])
        while graph.time < target - 1e-12:
            graph.advance(min(dt_default, target - graph.time))
        result = graph.evaluate(sample["inputs"])
        values: dict[str, Any] = {}
        for name in outputs:
            block = result.get(name)
            if not block:
                values[name] = None
                continue
            values[name] = block.get("out", block.get("y"))
        traces.append(
            {"t": target, "inputs": dict(sample["inputs"]), "outputs": values}
        )
    return traces


def _output_is_boolean(document: dict[str, Any], name: str) -> bool:
    for entry in document.get("outputs") or []:
        if entry.get("name") == name:
            return str(entry.get("type", "real")) == "boolean"
    return False


def _parse_oce_actuals(
    report: dict[str, Any],
    *,
    document: dict[str, Any],
    case_id: str,
    fixture: dict[str, Any],
) -> list[SampleTrace] | None:
    body = report.get("body", report)
    scenarios = body.get("scenarios") or []
    if not scenarios:
        return None
    by_name = {str(item.get("name")): item for item in scenarios}
    traces: list[SampleTrace] = []
    outputs = list(fixture["outputs"])
    for index, sample in enumerate(fixture["samples"]):
        scenario = by_name.get(f"s{index}") or (scenarios[index] if index < len(scenarios) else None)
        if scenario is None:
            return None
        values: dict[str, Any] = {}
        failures = {item.get("output"): item for item in scenario.get("failures") or []}
        for name in outputs:
            urn = interface_port_id(case_id, name)
            failure = failures.get(urn)
            if failure and "actual" in failure:
                values[name] = failure["actual"]
            elif _output_is_boolean(document, name):
                # Sentinel was equals=True and this output produced no failure.
                values[name] = True
            else:
                # Real sentinel matched (unexpected) or missing failure record.
                values[name] = SENTINEL_REAL
        traces.append(
            {"t": sample["t"], "inputs": dict(sample["inputs"]), "outputs": values}
        )
    return traces


def run_oce_traces(
    *,
    oce_bin: Path,
    case_id: str,
    document: dict[str, Any],
    fixture: dict[str, Any],
) -> tuple[str, list[SampleTrace] | None, str]:
    """Collect OCE output traces by verifying against sentinel expects."""
    normalized = normalize_cdl_document(document)
    cxf = cdl_document_to_cxf(normalized, case_id=case_id)
    scenarios = []
    for index, sample in enumerate(fixture["samples"]):
        inputs = {
            interface_port_id(case_id, name): value
            for name, value in sample["inputs"].items()
        }
        expect = []
        for name in fixture["outputs"]:
            if _output_is_boolean(document, name):
                expect.append(
                    {
                        "output": interface_port_id(case_id, name),
                        "from_s": 0,
                        "to_s": 0,
                        "equals": True,
                    }
                )
            else:
                expect.append(
                    {
                        "output": interface_port_id(case_id, name),
                        "from_s": 0,
                        "to_s": 0,
                        "equals": SENTINEL_REAL,
                    }
                )
        scenarios.append({"name": f"s{index}", "inputs": inputs, "expect": expect})
    vectors = {
        "schema": "oce/vectors/v1",
        "clock": {"step_s": float(fixture.get("dt", 1.0)), "horizon_s": 0},
        "scenarios": scenarios,
    }
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        subject = tmp_path / "subject.cxf.json"
        vec_path = tmp_path / "vectors.json"
        subject.write_text(json.dumps(cxf), encoding="utf-8")
        vec_path.write_text(json.dumps(vectors), encoding="utf-8")
        proc = subprocess.run(
            [
                str(oce_bin),
                "--render",
                "never",
                "verify",
                str(vec_path),
                "--subject",
                str(subject),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        stdout = proc.stdout
    if proc.returncode == 2:
        return "error", None, format_oce_error(stdout, proc.stderr)
    try:
        report = json.loads(stdout)
    except json.JSONDecodeError:
        return "error", None, format_oce_error(stdout, proc.stderr)
    traces = _parse_oce_actuals(
        report, document=document, case_id=case_id, fixture=fixture
    )
    if traces is None:
        return (
            "error",
            None,
            "OCE receipt did not include actuals for every sample/output",
        )
    return "ok", traces, ""


def run_obc_traces(
    *,
    obc_root: Path,
    document: dict[str, Any],
    fixture: dict[str, Any],
) -> tuple[str, list[SampleTrace] | None, str]:
    script = VALIDATION_ROOT / "obc" / "step_cdl.mjs"
    if not script.is_file():
        return "error", None, "validation/obc/step_cdl.mjs missing"
    normalized = normalize_cdl_document(document)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        doc_path = tmp_path / "document.json"
        fix_path = tmp_path / "fixture.json"
        doc_path.write_text(json.dumps(normalized), encoding="utf-8")
        fix_path.write_text(json.dumps(fixture), encoding="utf-8")
        proc = subprocess.run(
            [
                "node",
                str(script),
                "--obc-root",
                str(obc_root),
                "--document",
                str(doc_path),
                "--fixture",
                str(fix_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip()
        try:
            payload = json.loads(detail)
            detail = str(payload.get("error") or detail)
        except json.JSONDecodeError:
            pass
        status = "error" if proc.returncode == 2 or proc.returncode != 0 else "ok"
        return status, None, detail[:400]
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return "error", None, (proc.stdout or proc.stderr)[:400]
    traces = payload.get("samples")
    if not isinstance(traces, list):
        return "error", None, "obc stepper returned no samples"
    return "ok", traces, ""


def _compare_pair(
    left: list[SampleTrace],
    right: list[SampleTrace],
    *,
    outputs: list[str],
    tol: float,
    left_name: str,
    right_name: str,
) -> tuple[bool, float, int, int, str]:
    matched = 0
    points = 0
    worst = 0.0
    first = ""
    count = min(len(left), len(right))
    if len(left) != len(right):
        first = f"sample count {left_name}={len(left)} {right_name}={len(right)}"
    for index in range(count):
        t = left[index].get("t", index)
        for name in outputs:
            lv = (left[index].get("outputs") or {}).get(name)
            rv = (right[index].get("outputs") or {}).get(name)
            ok, err = values_agree(lv, rv, tol)
            points += 1
            if ok:
                matched += 1
            else:
                worst = max(worst, err)
                if not first:
                    first = (
                        f"{name} @ t={t:g} {left_name}={lv!r} {right_name}={rv!r}"
                    )
    ok = matched == points and points > 0 and len(left) == len(right)
    return ok, worst, matched, points, first


def compare_engine_traces(
    traces: dict[str, list[SampleTrace]],
    *,
    outputs: list[str],
    tol: float,
) -> dict[str, dict[str, Any]]:
    """Compare every pair of running engines; return per-engine verdict fields."""
    names = [name for name, series in traces.items() if series is not None]
    pairwise: dict[tuple[str, str], tuple[bool, float, int, int, str]] = {}
    for i, left in enumerate(names):
        for right in names[i + 1 :]:
            pairwise[(left, right)] = _compare_pair(
                traces[left],
                traces[right],
                outputs=outputs,
                tol=tol,
                left_name=left,
                right_name=right,
            )
    results: dict[str, dict[str, Any]] = {}
    for name in names:
        worst = 0.0
        matched = 0
        points = 0
        details: list[str] = []
        failed = False
        for (a, b), stats in pairwise.items():
            if name not in (a, b):
                continue
            ok, err, m, p, detail = stats
            worst = max(worst, err)
            matched += m
            points += p
            if not ok:
                failed = True
                if detail:
                    details.append(detail)
        if not points:
            # Sole running engine: traces exist but nothing was compared, so
            # report neither a match count nor an error bound.
            results[name] = {
                "status": "unverified",
                "max_error": None,
                "matched": None,
                "points": None,
                "detail": "trace produced / unverified (no peer engine ran this case)",
            }
        elif failed:
            results[name] = {
                "status": "fail",
                "max_error": worst,
                "matched": matched,
                "points": points,
                "detail": details[0] if details else "pairwise mismatch",
            }
        else:
            results[name] = {
                "status": "pass",
                "max_error": worst,
                "matched": matched,
                "points": points,
                "detail": "",
            }
    return results


def _manifest_default_tol() -> float:
    """Read cases.json defaults.lbnl_tol, falling back to DEFAULT_TOL."""
    path = VALIDATION_ROOT / "cases.json"
    if not path.is_file():
        return DEFAULT_TOL
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return DEFAULT_TOL
    defaults = doc.get("defaults") or {}
    try:
        return float(defaults.get("lbnl_tol", DEFAULT_TOL))
    except (TypeError, ValueError):
        return DEFAULT_TOL


def run_cdl_import_pairwise(
    case: dict[str, Any],
    *,
    obc_root: Path | None,
    oce_bin: Path | None,
) -> dict[str, dict[str, Any]]:
    """Run a cdl_import case through PyBog, OCE, and obc; compare pairwise.

    Status values match the harness (`pass`, `fail`, `unsupported`, `skip`, `error`).
    Engines that cannot officially run a block are `unsupported` (never `skip`).
    `skip` is reserved for a missing local toolchain.
    """
    try:
        document = load_document(case)
        fixture = load_fixture(case, document)
    except Exception as exc:  # noqa: BLE001 — keep the harness running
        detail = str(exc)[:400]
        return {
            name: {
                "status": "error",
                "max_error": None,
                "matched": None,
                "points": None,
                "detail": detail,
            }
            for name in ("pybog", "open_control_engine", "obc_nf_compiler")
        }
    tol = float(case.get("tol", case.get("lbnl_tol", _manifest_default_tol())))
    outputs = list(fixture["outputs"])
    results: dict[str, dict[str, Any]] = {}
    traces: dict[str, list[SampleTrace]] = {}

    try:
        traces["pybog"] = run_pybog_traces(document, fixture)
    except Exception as exc:  # noqa: BLE001 — report in the parity table
        results["pybog"] = {
            "status": "fail",
            "max_error": None,
            "matched": None,
            "points": None,
            "detail": str(exc)[:400],
        }

    reason = unsupported_engine_reason(document)

    if oce_bin and Path(oce_bin).is_file():
        if reason:
            results["open_control_engine"] = {
                "status": "unsupported",
                "detail": reason,
                "max_error": None,
                "matched": None,
                "points": None,
            }
        else:
            status, series, detail = run_oce_traces(
                oce_bin=Path(oce_bin),
                case_id=str(case["id"]),
                document=document,
                fixture=fixture,
            )
            if status != "ok" or series is None:
                results["open_control_engine"] = {
                    "status": "error",
                    "detail": detail[:400] if detail else "OCE trace collection failed",
                    "max_error": None,
                    "matched": None,
                    "points": None,
                }
            else:
                traces["open_control_engine"] = series
    else:
        results["open_control_engine"] = {
            "status": "skip",
            "detail": "OCE_BIN not set (local quick mode)",
            "max_error": None,
            "matched": None,
            "points": None,
        }

    if obc_root and Path(obc_root).is_dir():
        if reason:
            results["obc_nf_compiler"] = {
                "status": "unsupported",
                "detail": reason,
                "max_error": None,
                "matched": None,
                "points": None,
            }
        else:
            status, series, detail = run_obc_traces(
                obc_root=Path(obc_root),
                document=document,
                fixture=fixture,
            )
            if status != "ok" or series is None:
                results["obc_nf_compiler"] = {
                    "status": "error",
                    "detail": detail[:400] if detail else "obc stepper failed",
                    "max_error": None,
                    "matched": None,
                    "points": None,
                }
            else:
                traces["obc_nf_compiler"] = series
    else:
        results["obc_nf_compiler"] = {
            "status": "skip",
            "detail": "OBC_ROOT not set (clone normalframework/obc at pins.json commit)",
            "max_error": None,
            "matched": None,
            "points": None,
        }

    compared = compare_engine_traces(traces, outputs=outputs, tol=tol)
    for name, verdict in compared.items():
        results[name] = verdict
    return results
