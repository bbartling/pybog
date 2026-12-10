"""CXF graph parity: pybog normalizer vs obc parser export."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from validation.harness.compare_cxf_graph import compare_cxf_graphs
from validation.harness.cxf_parity_run import MANIFEST, run_corpus

ROOT = Path(__file__).resolve().parents[1]
OBC_NORMALIZER = ROOT / "validation" / "obc" / "normalize_cxf_graph.mts"


def test_manifest_sha256_pins() -> None:
    """Entries that declare sha256 must match the file bytes under OBC_ROOT."""
    import hashlib

    obc_root = os.environ.get("OBC_ROOT")
    if not obc_root:
        pytest.skip("OBC_ROOT not set")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    from validation.harness.cxf_parity_run import _cxf_jsonld

    checked = 0
    for entry in manifest["sequences"]:
        expected = entry.get("sha256")
        if not expected:
            continue
        path = _cxf_jsonld(Path(obc_root), entry)
        assert path.is_file(), f"missing {path}"
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == expected.lower(), f"{entry['id']}: {digest} != {expected}"
        checked += 1
    assert checked >= 1


def test_compare_cxf_graphs_classifies_mismatches() -> None:
    left = {
        "blocks": [{"path": "a", "class": "Buildings.Controls.OBC.CDL.Reals.Add", "parameters": {}}],
        "connections": [{"from": "b.y", "to": "a.u1"}],
    }
    right = {
        "blocks": [
            {"path": "a", "class": "Buildings.Controls.OBC.CDL.Reals.Multiply", "parameters": {"k": 1}},
        ],
        "connections": [],
    }
    result = compare_cxf_graphs(left, right)
    assert not result.match
    kinds = {m.kind for m in result.mismatches}
    assert "type_mismatch" in kinds
    assert "parameter_mismatch" in kinds
    assert "missing_connection" in kinds


@pytest.mark.parametrize(
    "sequence_id",
    [entry["id"] for entry in json.loads(MANIFEST.read_text(encoding="utf-8"))["sequences"]],
)
def test_cxf_graph_matches_obc(sequence_id: str) -> None:
    obc_root = os.environ.get("OBC_ROOT")
    if not obc_root:
        pytest.skip("OBC_ROOT not set (pin normalframework/obc at validation/pins.json commit)")
    obc_path = Path(obc_root)
    if not (obc_path / "src" / "parser.ts").is_file():
        pytest.skip("OBC_ROOT does not look like an obc checkout")

    results = {r.sequence_id: r for r in run_corpus(obc_path)}
    assert sequence_id in results
    row = results[sequence_id]
    assert row.compare.match, row.compare.format_report()


def test_obc_normalizer_available_with_obc_root() -> None:
    obc_root = os.environ.get("OBC_ROOT")
    if not obc_root:
        pytest.skip("OBC_ROOT not set")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    rel = manifest["sequences"][0]["cxf"]
    jsonld = Path(obc_root) / "cxf" / "modelica-buildings" / rel
    from shutil import which

    npx = which("npx.cmd") or which("npx") or "npx"
    proc = subprocess.run(
        [npx, "tsx", str(OBC_NORMALIZER), "--input", str(jsonld)],
        cwd=ROOT / "validation" / "obc",
        env={**os.environ, "OBC_ROOT": obc_root},
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    doc = json.loads(proc.stdout)
    assert doc["schema_version"] == 1
    assert doc["blocks"]