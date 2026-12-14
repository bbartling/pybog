"""Build every active Workbench packet under bogs-final/ (calls pybog).

Run from anywhere with pybog installed:

    python tools/wb_queue/build_all_packets.py
    python C:\\Users\\ben\\Documents\\bogs-final\\build_all_packets.py

Each save runs PyBog assert_valid_bog. After building, Niagara BogCheck (nre)
is required by default; use --no-bogcheck to skip or --bogcheck-auto to run
only when nre.exe is findable.

Or per-folder:  .\\rebuild_bog.ps1
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

_WB_QUEUE = Path(__file__).resolve().parent
if str(_WB_QUEUE) not in sys.path:
    sys.path.insert(0, str(_WB_QUEUE))

from paths import BOGS_FINAL, PYBOG

if str(PYBOG) not in sys.path:
    sys.path.insert(0, str(PYBOG))

from bog_builder import BogFolderBuilder
from bog_builder.bog_inspect import assert_valid_bog
from bog_builder.cdl import import_cdl_json
from bog_builder.cdl.compose import install_pid_loop, install_ramp

ROOT = BOGS_FINAL
CDL = "Buildings.Controls.OBC.CDL."


def _write_json(path: Path, doc: dict) -> None:
    path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")


def _clear_bogs(folder: Path) -> None:
    """Delete prior .bog files so a rebuild never leaves stale archives."""
    if not folder.is_dir():
        return
    for bog in folder.glob("*.bog"):
        bog.unlink()
        print("removed", bog.relative_to(ROOT))


def _save(builder: BogFolderBuilder, path: Path) -> None:
    builder.save(str(path))
    assert_valid_bog(path)
    print("wrote", path.relative_to(ROOT))


def _rebuild_ps1(folder: Path, hint: str) -> None:
    (folder / "rebuild_bog.ps1").write_text(
        f"""# Rebuild this packet's .bog files (calls pybog / BogFolderBuilder).
#   cd {folder.relative_to(ROOT.parent)}
#   .\\rebuild_bog.ps1
#
# {hint}

$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
python (Join-Path (Split-Path $PSScriptRoot -Parent) 'build_all_packets.py') -Packet $((Split-Path $PSScriptRoot -Leaf))
""",
        encoding="utf-8",
    )


# ---------------------------------------------------------------------------
# 1) TrueDelay cold-start (already has dedicated build_packet.py)
# ---------------------------------------------------------------------------


def _run_vendored_packet(packet_subdir: str, dest: Path) -> None:
    """Run a packet script shipped under tools/wb_queue/packets/ into *dest*."""
    import runpy

    script = Path(__file__).resolve().parent / "packets" / packet_subdir / "build_packet.py"
    if not script.is_file():
        raise FileNotFoundError(
            f"missing vendored packet script {script} — expected under tools/wb_queue/packets/"
        )
    dest.mkdir(parents=True, exist_ok=True)
    # Packet scripts write next to HERE (= their directory). Keep a copy under
    # bogs-final so Workbench packets stay self-contained there too.
    local = dest / "build_packet.py"
    if not local.is_file() or local.read_bytes() != script.read_bytes():
        shutil.copy2(script, local)
    runpy.run_path(str(local), run_name="__main__")


def build_truedelay_oneshot_overlap() -> None:
    folder = ROOT / "wb-punchlist-w-truedelay-oneshot-overlap"
    _run_vendored_packet("truedelay_oneshot_overlap", folder)


def build_truedelay_coldstart() -> None:
    folder = ROOT / "wb-punchlist-w-truedelay-coldstart"
    _run_vendored_packet("truedelay_coldstart", folder)


# ---------------------------------------------------------------------------
# 2) Ramp + NumericDelay
# ---------------------------------------------------------------------------


def build_ramp() -> None:
    folder = ROOT / "wb-punchlist-w-ramp"
    folder.mkdir(exist_ok=True)

    doc = {
        "name": "ramp_0p5_per_s",
        "inputs": [
            {"name": "u", "type": "real", "default": 0.0},
            {"name": "active", "type": "boolean", "default": False},
        ],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "ram",
                "class": CDL + "Reals.Ramp",
                "parameters": {"raisingSlewRate": 0.5},
            }
        ],
        "connections": [
            {"from": "u", "to": "ram.u"},
            {"from": "active", "to": "ram.active"},
            {"from": "ram.y", "to": "y"},
        ],
    }
    _write_json(folder / "ramp_0p5_per_s.json", doc)
    b = import_cdl_json(doc, policy="exploratory", dev_note=True, handle_base=0x6000)
    _save(b, folder / "ramp_from_cdl.bog")

    # Hand probe: NumericDelay alone (defaults / Update Time / Max Step Size)
    nd = BogFolderBuilder("numeric_delay_probe", handle_base=0x6100)
    nd.add_numeric_writable("in_value", default_value=0.0, precision=2)
    nd.add_numeric_writable("out_value", default_value=0.0, precision=2)
    nd.add_numeric_delay("delay", update_time="1000", max_step_size=0.5)
    nd.add_link("in_value", "out", "delay", "in")
    nd.add_link("delay", "out", "out_value", "in16")
    nd.set_text_note(
        "numeric_delay_probe: kitControl NumericDelay\n"
        "Update Time=1000 ms, Max Step Size=0.5\n"
        "Force in_value 0→10; watch out_value step ~0.5/s.\n"
        "Then leave Update Time / Max Step Size at stock defaults on a fresh "
        "NumericDelay from the palette and note the defaults."
    )
    _save(nd, folder / "numeric_delay_probe.bog")

    # Restart probe: active false while NumericDelay still ramps (known gap)
    rp = BogFolderBuilder("ramp_restart_probe", handle_base=0x6200)
    rp.add_numeric_writable("u", default_value=10.0, precision=2)
    rp.add_boolean_writable("active", default_value=False)
    rp.add_numeric_writable("y", default_value=0.0, precision=2)
    install_ramp(rp, "ram", {"raisingSlewRate": 0.5})
    rp.add_link("u", "out", "ram__lim", "in")
    rp.add_link("u", "out", "ram", "inFalse")
    rp.add_link("active", "out", "ram", "inSwitch")
    rp.add_link("ram", "out", "y", "in16")
    rp.set_text_note(
        "ramp_restart_probe: CDL Reals.Ramp lowering\n"
        "While active=false, y should equal u (CDL). NumericDelay may keep "
        "ramping underneath — flip active true and note whether y jumps from "
        "u or continues from the delay's internal state."
    )
    _save(rp, folder / "ramp_restart_probe.bog")

    (folder / "Ramp.mo").write_text(
        """within Buildings.Controls.OBC.CDL.Reals;
block Ramp
  "Limit the rate of change of the input when active is true; otherwise y = u"
  parameter Real raisingSlewRate(min=0.0001) "Maximum rise rate of y";
  parameter Real fallingSlewRate = -raisingSlewRate "Maximum fall rate of y";
  parameter Real Td(min=0.001)=0.001 "Time constant for derivative approximation";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput u "Input";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput active "When true, rate-limit u";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput y "Rate-limited output";
end Ramp;
""",
        encoding="utf-8",
    )
    (folder / "README.md").write_text(
        """# Workbench packet — `Reals.Ramp` + NumericDelay

**Why:** Ramp stays `undemonstrated` (NumericDelay keeps moving while `active` is false; `fallingSlewRate`/`Td` not exported). NumericDelay stock defaults are also undocumented in the kitControl guide.

## Archives

| File | Focus |
| --- | --- |
| `ramp_from_cdl.bog` | pybog CDL-JSON import of Ramp |
| `ramp_restart_probe.bog` | Same lowering with writables; restart test |
| `numeric_delay_probe.bog` | NumericDelay step rate + palette defaults |

## Pass checks

1. AD quiet on all three.
2. **NumericDelay:** force `in_value` 0→10; `out_value` climbs ~0.5 per second. Open a fresh palette NumericDelay; record Update Time and Max Step Size defaults.
3. **Ramp restart:** set `u=10`, `active=false` for ~10 s, then `active=true`. Does `y` start from 10 (CDL) or from a lower ramped value (NumericDelay kept running)?

```powershell
.\\rebuild_bog.ps1
```
""",
        encoding="utf-8",
    )
    _rebuild_ps1(folder, "Builds ramp_from_cdl + NumericDelay/restart probes.")


# ---------------------------------------------------------------------------
# 3) PID Td + k≠1
# ---------------------------------------------------------------------------


def build_pid_td() -> None:
    folder = ROOT / "wb-punchlist-w-pid-td"
    folder.mkdir(exist_ok=True)

    # k≠1 PI pair: PyBog Ki=60/Ti (no k) vs hand Ki that wrongly includes k
    b = BogFolderBuilder("pid_k_not_1", handle_base=0x7000)
    b.add_numeric_writable("sp", default_value=15.0, precision=2)
    b.add_numeric_writable("cv", default_value=20.0, precision=2)
    # PyBog: k=2, Ti=60 → KP=2, KI=1
    install_pid_loop(
        b,
        "Loop_Pybog_k2",
        {"k": 2.0, "Ti": 60.0, "yMin": 0.0, "yMax": 100.0, "reverseActing": False},
    )
    # Hand reference with same KP/KI
    b.add_loop_point(
        "Loop_Hand_k2",
        properties={
            "proportionalConstant": {"value": 2.0},
            "integralConstant": {"value": 1.0},
            "loopEnable": {"value": True},
            "minimumOutput": {"value": 0.0},
            "maximumOutput": {"value": 100.0},
        },
    )
    # Wrong theory: KI = 60*k/Ti = 2
    b.add_loop_point(
        "Loop_Wrong_Ki_includes_k",
        properties={
            "proportionalConstant": {"value": 2.0},
            "integralConstant": {"value": 2.0},
            "loopEnable": {"value": True},
            "minimumOutput": {"value": 0.0},
            "maximumOutput": {"value": 100.0},
        },
    )
    for name in ("Loop_Pybog_k2", "Loop_Hand_k2", "Loop_Wrong_Ki_includes_k"):
        out = f"out_{name}"
        b.add_numeric_writable(out, precision=4)
        b.add_link("cv", "out", name, "controlledVariable")
        b.add_link("sp", "out", name, "setpoint")
        b.add_link(name, "out", out, "in16")
    b.set_text_note(
        "pid_k_not_1: k=2, Ti=60 s, Direct, limits 0-100, SP=15 CV=20\n"
        "PyBog writes KP=k/r=2, KI=60/Ti=1 (k NOT in KI).\n"
        "Expect Loop_Pybog_k2 ≈ Loop_Hand_k2, and BOTH diverge from "
        "Loop_Wrong_Ki_includes_k (KI=2)."
    )
    _save(b, folder / "pid_k_not_1.bog")

    # Td / derivativeConstant probe — write Td as LoopPoint derivativeConstant
    td = BogFolderBuilder("pid_td_probe", handle_base=0x7100)
    td.add_numeric_writable("sp", default_value=15.0, precision=2)
    td.add_numeric_writable("cv", default_value=15.0, precision=2)
    td.add_numeric_writable("out_pi", precision=4)
    td.add_numeric_writable("out_pid_td60", precision=4)
    # PI baseline
    td.add_loop_point(
        "Loop_PI",
        properties={
            "proportionalConstant": {"value": 1.0},
            "integralConstant": {"value": 1.0},
            "loopEnable": {"value": True},
            "minimumOutput": {"value": 0.0},
            "maximumOutput": {"value": 100.0},
        },
    )
    # Same + derivativeConstant = 60 (guess: seconds — confirm on station)
    td.add_loop_point(
        "Loop_PID_Td60",
        properties={
            "proportionalConstant": {"value": 1.0},
            "integralConstant": {"value": 1.0},
            "derivativeConstant": {"value": 60.0},
            "loopEnable": {"value": True},
            "minimumOutput": {"value": 0.0},
            "maximumOutput": {"value": 100.0},
        },
    )
    for loop, mon in (("Loop_PI", "out_pi"), ("Loop_PID_Td60", "out_pid_td60")):
        td.add_link("cv", "out", loop, "controlledVariable")
        td.add_link("sp", "out", loop, "setpoint")
        td.add_link(loop, "out", mon, "in16")
    td.set_text_note(
        "pid_td_probe: does LoopPoint honor derivativeConstant?\n"
        "1) Open Loop_PID_Td60 properties — what unit/value does Workbench show?\n"
        "2) With SP=CV=15 both outs ~0. Step CV to 25 quickly; compare "
        "out_pi vs out_pid_td60. A derivative kick on Td60 means the slot works.\n"
        "3) Note whether Td looks like seconds or repeats/minute."
    )
    _save(td, folder / "pid_td_probe.bog")

    # CDL-JSON twin for k≠1 (exploratory; Td still dropped)
    doc = {
        "name": "pid_k2_ti60",
        "inputs": [
            {"name": "u_s", "type": "real", "default": 15.0},
            {"name": "u_m", "type": "real", "default": 20.0},
        ],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "con",
                "class": CDL + "Reals.PID",
                "parameters": {
                    "controllerType": "PI",
                    "k": 2.0,
                    "Ti": 60.0,
                    "yMin": 0.0,
                    "yMax": 100.0,
                    "reverseActing": False,
                },
            }
        ],
        "connections": [
            {"from": "u_s", "to": "con.u_s"},
            {"from": "u_m", "to": "con.u_m"},
            {"from": "con.y", "to": "y"},
        ],
    }
    _write_json(folder / "pid_k2_ti60.json", doc)
    cdl_b = import_cdl_json(doc, policy="exploratory", dev_note=True, handle_base=0x7200)
    _save(cdl_b, folder / "pid_k2_from_cdl.bog")

    (folder / "PID.mo").write_text(
        """within Buildings.Controls.OBC.CDL.Reals;
block PID
  "P, PI, PD, or PID controller"
  parameter Buildings.Controls.OBC.CDL.Types.SimpleController controllerType=
    Buildings.Controls.OBC.CDL.Types.SimpleController.PI;
  parameter Real k(min=0)=1 "Gain";
  parameter Real Ti(min=0)=0.5 "Integral time (s)";
  parameter Real Td(min=0)=0.1 "Derivative time (s)";
  parameter Real yMax=1 "Upper limit of output";
  parameter Real yMin=0 "Lower limit of output";
  parameter Boolean reverseActing=true "Reverse acting";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput u_s "Set point";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput u_m "Measurement";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput y "Control output";
end PID;
""",
        encoding="utf-8",
    )
    (folder / "README.md").write_text(
        """# Workbench packet — PID `k≠1` + `Td` / derivativeConstant

**Why:** PI with `k=1` is station-checked. Still open: integral scaling when `k≠1`, and whether LoopPoint `derivativeConstant` can carry CDL `Td`.

## Archives

| File | Focus |
| --- | --- |
| `pid_k_not_1.bog` | PyBog k=2 vs hand KP/KI=2/1 vs wrong KI=2 |
| `pid_td_probe.bog` | PI vs LoopPoint with derivativeConstant=60 |
| `pid_k2_from_cdl.bog` | CDL-JSON import twin |

## Pass checks

1. AD quiet.
2. **k≠1:** SP=15 CV=20; after ~30–60 s, `out_Loop_Pybog_k2` ≈ `out_Loop_Hand_k2`, and both differ from `out_Loop_Wrong_Ki_includes_k`.
3. **Td:** record Workbench display of `derivativeConstant`; step CV and note if Td60 kicks vs PI.

```powershell
.\\rebuild_bog.ps1
```
""",
        encoding="utf-8",
    )
    _rebuild_ps1(folder, "Builds pid_k_not_1, pid_td_probe, pid_k2_from_cdl.")


# ---------------------------------------------------------------------------
# 4) SampleTrigger timing
# ---------------------------------------------------------------------------


def build_sampletrigger() -> None:
    folder = ROOT / "wb-punchlist-w-sampletrigger"
    folder.mkdir(exist_ok=True)
    # Reuse station-check builder
    from examples.station_checks.build_station_checks import (  # type: ignore
        populate_sample_trigger,
    )

    b = BogFolderBuilder("sample_trigger_check", handle_base=0x8000)
    populate_sample_trigger(b)
    b.set_text_note(
        "sample_trigger: MultiVibrator(10s) + OneShot → Counter\n"
        "Record wall time of first last_pulse after folder enable, then next 3.\n"
        "Spacing ≈10 s? First pulse at t≈0 or t≈10?"
    )
    _save(b, folder / "sample_trigger.bog")

    # Also copy committed bog for convenience
    src = PYBOG / "examples" / "station_checks" / "bogs" / "sample_trigger.bog"
    if src.is_file():
        shutil.copy2(src, folder / "sample_trigger_committed.bog")

    (folder / "SampleTrigger.mo").write_text(
        """within Buildings.Controls.OBC.CDL.Logical.Sources;
block SampleTrigger
  "Generate sample trigger pulses at fixed period"
  parameter Real period(min=1E-3) "Sample period (s)";
  parameter Real shift(min=0)=0 "Shift time (s) of first trigger";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput y "True at each sample";
end SampleTrigger;
""",
        encoding="utf-8",
    )
    _write_json(
        folder / "sample_trigger.json",
        {
            "name": "sample_trigger_cdl",
            "outputs": [{"name": "y", "type": "boolean"}],
            "blocks": [
                {
                    "id": "tri",
                    "class": CDL + "Logical.Sources.SampleTrigger",
                    "parameters": {"period": 10.0, "shift": 0.0},
                }
            ],
            "connections": [{"from": "tri.y", "to": "y"}],
        },
    )
    (folder / "README.md").write_text(
        """# Workbench packet — SampleTrigger timing

**Why:** Sampler / ZeroOrderHold / SampleTrigger still block commissioning (`offline_substitute`: shift/pulse width). Need first-pulse phase and period on station.

## Archives

| File | Focus |
| --- | --- |
| `sample_trigger.bog` | MultiVibrator 10 s + OneShot + Counter |

## Pass checks

1. AD quiet; enable folder; note wall clock.
2. Record time of first `last_pulse` true and next three `pulse_count` bumps.
3. Spacing ≈ 10 s? First pulse near t=0 or t=10?

```powershell
.\\rebuild_bog.ps1
```
""",
        encoding="utf-8",
    )
    _rebuild_ps1(folder, "Rebuilds sample_trigger.bog from station_checks populators.")


# ---------------------------------------------------------------------------
# 5) FallingEdge
# ---------------------------------------------------------------------------


def build_fallingedge() -> None:
    folder = ROOT / "wb-punchlist-w-fallingedge"
    folder.mkdir(exist_ok=True)

    doc = {
        "name": "falling_edge",
        "inputs": [{"name": "u", "type": "boolean", "default": True}],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [{"id": "fal", "class": CDL + "Logical.FallingEdge", "parameters": {}}],
        "connections": [{"from": "u", "to": "fal.u"}, {"from": "fal.y", "to": "y"}],
    }
    _write_json(folder / "falling_edge.json", doc)
    b = import_cdl_json(doc, policy="exploratory", dev_note=True, handle_base=0x9000)
    _save(b, folder / "falling_edge_from_cdl.bog")

    # Explicit probe with monitors
    p = BogFolderBuilder("falling_edge_probe", handle_base=0x9100)
    p.add_boolean_writable("u", default_value=True)
    p.add_boolean_writable("y", default_value=False)
    p.add_boolean_writable("out_not", default_value=False)
    p.add_not("n")
    p.add_one_shot("shot")
    p.add_link("u", "out", "n", "in")
    p.add_link("n", "out", "shot", "in")
    p.add_link("shot", "out", "y", "in16")
    p.add_link("n", "out", "out_not", "in16")
    p.set_text_note(
        "falling_edge_probe: Not(u) → OneShot → y\n"
        "Start with u=true. Drop u false — y should pulse once.\n"
        "Raise u — no pulse. Drop again — pulse. Note OneShot width."
    )
    _save(p, folder / "falling_edge_probe.bog")

    (folder / "FallingEdge.mo").write_text(
        """within Buildings.Controls.OBC.CDL.Logical;
block FallingEdge
  "Output true when the input falls from true to false"
  parameter Boolean pre_u_start=false "Start value of pre(u)";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput u;
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput y;
end FallingEdge;
""",
        encoding="utf-8",
    )
    (folder / "README.md").write_text(
        """# Workbench packet — `Logical.FallingEdge`

**Why:** Blocks 19 G36 sequences (1 as sole blocker). Lowering is Not + OneShot; confirm pulse on falling edge only and note pulse width vs CDL one-step edge.

## Pass checks

1. AD quiet.
2. `u` true→false: `y` pulses once.
3. `u` false→true: no pulse.
4. Record approximate OneShot duration (ms).

```powershell
.\\rebuild_bog.ps1
```
""",
        encoding="utf-8",
    )
    _rebuild_ps1(folder, "Builds falling_edge_from_cdl + probe.")


# ---------------------------------------------------------------------------
# 6) Modulo negative sign
# ---------------------------------------------------------------------------


def build_modulo() -> None:
    folder = ROOT / "wb-punchlist-w-modulo"
    folder.mkdir(exist_ok=True)

    doc = {
        "name": "modulo_probe_doc",
        "inputs": [
            {"name": "u1", "type": "real", "default": -7.0},
            {"name": "u2", "type": "real", "default": 3.0},
        ],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [{"id": "mod", "class": CDL + "Reals.Modulo", "parameters": {}}],
        "connections": [
            {"from": "u1", "to": "mod.u1"},
            {"from": "u2", "to": "mod.u2"},
            {"from": "mod.y", "to": "y"},
        ],
    }
    _write_json(folder / "modulo.json", doc)
    b = import_cdl_json(doc, policy="exploratory", dev_note=True, handle_base=0xA000)
    _save(b, folder / "modulo_from_cdl.bog")

    p = BogFolderBuilder("modulo_sign_probe", handle_base=0xA100)
    cases = [
        ("pos", 7.0, 3.0),
        ("neg_num", -7.0, 3.0),
        ("neg_den", 7.0, -3.0),
        ("both_neg", -7.0, -3.0),
    ]
    for name, a, bval in cases:
        p.add_numeric_writable(f"u1_{name}", default_value=a, precision=2)
        p.add_numeric_writable(f"u2_{name}", default_value=bval, precision=2)
        p.add_numeric_writable(f"y_{name}", precision=4)
        p.add_modulus(f"mod_{name}")
        p.add_link(f"u1_{name}", "out", f"mod_{name}", "inA")
        p.add_link(f"u2_{name}", "out", f"mod_{name}", "inB")
        p.add_link(f"mod_{name}", "out", f"y_{name}", "in16")
    p.set_text_note(
        "modulo_sign_probe: kitControl Modulus for signed operands\n"
        "CDL mod(u1,u2) takes the sign of u2.\n"
        "Record y_pos, y_neg_num, y_neg_den, y_both_neg.\n"
        "Expected CDL: 7%3=1, (-7)%3=2, 7%(-3)=-2, (-7)%(-3)=-1 (approx)."
    )
    _save(p, folder / "modulo_sign_probe.bog")

    (folder / "Modulo.mo").write_text(
        """within Buildings.Controls.OBC.CDL.Reals;
block Modulo
  "Output the remainder of the first input divided by the second (>=0 remainder with sign of u2)"
  Buildings.Controls.OBC.CDL.Interfaces.RealInput u1 "Dividend";
  Buildings.Controls.OBC.CDL.Interfaces.RealInput u2 "Divisor";
  Buildings.Controls.OBC.CDL.Interfaces.RealOutput y "Remainder";
end Modulo;
""",
        encoding="utf-8",
    )
    (folder / "README.md").write_text(
        """# Workbench packet — `Reals.Modulo` sign

**Why:** Still `undemonstrated` — CDL takes the sign of `u2`; kitControl Modulus guide is silent on negatives.

## Pass checks

1. AD quiet.
2. Read `y_pos`, `y_neg_num`, `y_neg_den`, `y_both_neg`.
3. Compare to CDL-ish expectations in the wire-sheet note.

```powershell
.\\rebuild_bog.ps1
```
""",
        encoding="utf-8",
    )
    _rebuild_ps1(folder, "Builds modulo_from_cdl + modulo_sign_probe.")


# ---------------------------------------------------------------------------
# 7) TrueFalseHold / startup OneShot (explicit)
# ---------------------------------------------------------------------------


def build_truefalsehold() -> None:
    folder = ROOT / "wb-punchlist-w-truefalsehold-startup"
    folder.mkdir(exist_ok=True)

    from examples.station_checks.build_station_checks import (  # type: ignore
        populate_startup_oneshot_delay,
    )

    b = BogFolderBuilder("startup_oneshot_delay_check", handle_base=0xB000)
    populate_startup_oneshot_delay(b)
    b.set_text_note(
        "startup_oneshot_delay: start_signal defaults TRUE\n"
        "Cold start (disable/enable folder): does out_one_shot pulse?\n"
        "Does out_boolean_delay begin On Delay while in is true?\n"
        "Then toggle start_signal false→true manually and compare."
    )
    _save(b, folder / "startup_oneshot_delay.bog")

    # Full TrueFalseHold from CDL-JSON (exploratory)
    doc = {
        "name": "true_false_hold",
        "inputs": [{"name": "u", "type": "boolean", "default": True}],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [
            {
                "id": "hol",
                "class": CDL + "Logical.TrueFalseHold",
                "parameters": {
                    "trueHoldDuration": 2.0,
                    "falseHoldDuration": 2.0,
                },
            }
        ],
        "connections": [{"from": "u", "to": "hol.u"}, {"from": "hol.y", "to": "y"}],
    }
    _write_json(folder / "true_false_hold.json", doc)
    h = import_cdl_json(doc, policy="exploratory", dev_note=True, handle_base=0xB100)
    _save(h, folder / "true_false_hold_from_cdl.bog")

    # Copy mo from archive if present
    arch_mo = (
        ROOT
        / "archive"
        / "2026-12-12-wb-pass"
        / "wb-punchlist-w-truefalsehold"
        / "TrueFalseHold.mo"
    )
    if arch_mo.is_file():
        shutil.copy2(arch_mo, folder / "TrueFalseHold.mo")
    else:
        (folder / "TrueFalseHold.mo").write_text(
            """within Buildings.Controls.OBC.CDL.Logical;
block TrueFalseHold
  parameter Real trueHoldDuration(min=0) "true hold time (s)";
  parameter Real falseHoldDuration(min=0)=trueHoldDuration "false hold time (s)";
  Buildings.Controls.OBC.CDL.Interfaces.BooleanInput u;
  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput y;
end TrueFalseHold;
""",
            encoding="utf-8",
        )

    (folder / "README.md").write_text(
        """# Workbench packet — TrueFalseHold startup edge (explicit)

**Why:** 21 G36 sequences; commissioning still blocks on start-up hold (`pre(y)=u`). Earlier packet was AD-quiet; this one asks for a filled table.

## Archives

| File | Focus |
| --- | --- |
| `startup_oneshot_delay.bog` | Does enable count as a rising edge? |
| `true_false_hold_from_cdl.bog` | Full TrueFalseHold lowering |

## Pass checks — fill this table

| Scenario | `out_one_shot` | `out_boolean_delay` |
| --- | --- | --- |
| Folder enable / restart (`start_signal` true) | | |
| Manual `start_signal` false→true | | |

If OneShot **pulses at enable**, TrueFalseHold start-up hold can likely commission. If not, the gap stands.

```powershell
.\\rebuild_bog.ps1
```
""",
        encoding="utf-8",
    )
    _rebuild_ps1(folder, "Builds startup_oneshot_delay + true_false_hold_from_cdl.")


# ---------------------------------------------------------------------------
# 8) Latch + LeadLag (bonus station checks)
# ---------------------------------------------------------------------------


def build_latch_leadlag() -> None:
    folder = ROOT / "wb-punchlist-w-latch-leadlag"
    folder.mkdir(exist_ok=True)
    from examples.station_checks.build_station_checks import (  # type: ignore
        populate_latch_pulse,
        populate_leadlag_reltime,
    )

    lat = BogFolderBuilder("latch_pulse_check", handle_base=0xC000)
    populate_latch_pulse(lat)
    lat.set_text_note(
        "latch_pulse: OneShot time=3s clocks BooleanLatch\n"
        "Pulse set_u ~1s; note out_one_shot width and out_latch.\n"
        "Assert clear_in; latch should clear. Drop clear, raise set_u again."
    )
    _save(lat, folder / "latch_pulse.bog")

    ll = BogFolderBuilder("leadlag_reltime_check", handle_base=0xC100)
    populate_leadlag_reltime(ll)
    ll.set_text_note(
        "leadlag_reltime: maxRuntime raw XML = 90000\n"
        "Open LeadLag_RelTime_Probe properties — does Workbench show 90 s or 90000 s?"
    )
    _save(ll, folder / "leadlag_reltime.bog")

    (folder / "README.md").write_text(
        """# Workbench packet — Latch pulse + LeadLag RelTime

Bonus station checks from `examples/station_checks` (tables still empty).

## Pass checks

1. **Latch:** set pulse width; clear wins; re-set after clear.
2. **LeadLag:** record displayed `maxRuntime` for raw 90000.

```powershell
.\\rebuild_bog.ps1
```
""",
        encoding="utf-8",
    )
    _rebuild_ps1(folder, "Builds latch_pulse + leadlag_reltime.")


# ---------------------------------------------------------------------------
# 9) Convenience: station_checks_all
# ---------------------------------------------------------------------------


def build_station_all() -> None:
    folder = ROOT / "wb-punchlist-w-station-all"
    folder.mkdir(exist_ok=True)
    src = PYBOG / "examples" / "station_checks" / "bogs" / "station_checks_all.bog"
    # Regenerate fresh
    import sys

    if str(PYBOG) not in sys.path:
        sys.path.insert(0, str(PYBOG))
    from examples.station_checks.build_station_checks import build_combined

    path = build_combined(folder)
    print("wrote", path.relative_to(ROOT))
    if src.is_file():
        shutil.copy2(src, folder / "station_checks_all_committed.bog")
    (folder / "README.md").write_text(
        """# Workbench packet — all station_checks in one bog

Paste `station_checks_all.bog` into an empty folder. Subfolders for PID, startup,
SampleTrigger, LeadLag, Latch, BooleanSelect.

Good smoke pass if you want one import. Prefer focused packets for careful timing.

```powershell
.\\rebuild_bog.ps1
```
""",
        encoding="utf-8",
    )
    _rebuild_ps1(folder, "Regenerates station_checks_all.bog.")


def build_sampler_family() -> None:
    """Sampler + ZeroOrderHold + SampleTrigger phase/pulse."""
    folder = ROOT / "wb-punchlist-w-sampler-family"
    folder.mkdir(exist_ok=True)
    for stem, cls, period in (
        ("sampler_1s", "Discrete.Sampler", 1.0),
        ("zoh_1s", "Discrete.ZeroOrderHold", 1.0),
        ("sample_trigger_2s", "Logical.Sources.SampleTrigger", 2.0),
    ):
        if cls.endswith("SampleTrigger"):
            doc = {
                "name": stem,
                "inputs": [],
                "outputs": [{"name": "y", "type": "boolean"}],
                "blocks": [
                    {
                        "id": "st",
                        "class": CDL + cls,
                        "parameters": {"period": period, "shift": 0.0},
                    }
                ],
                "connections": [{"from": "st", "to": "y"}],
            }
        else:
            doc = {
                "name": stem,
                "inputs": [{"name": "u", "type": "real", "default": 0.0}],
                "outputs": [{"name": "y", "type": "real"}],
                "blocks": [
                    {
                        "id": "s",
                        "class": CDL + cls,
                        "parameters": {"samplePeriod": period},
                    }
                ],
                "connections": [
                    {"from": "u", "to": "s.u"},
                    {"from": "s", "to": "y"},
                ],
            }
        _write_json(folder / f"{stem}.json", doc)
        # Disjoint handles: pasting this packet into one BOG_TESTING folder must not clash.
        bases = {
            "sampler_1s": 0xD000,
            "zoh_1s": 0xE000,
            "sample_trigger_2s": 0xF000,
        }
        _save(
            import_cdl_json(
                doc, policy="exploratory", dev_note=True, handle_base=bases[stem]
            ),
            folder / f"{stem}.bog",
        )
    (folder / "README.md").write_text(
        """# Sampler family (SampleTrigger / Sampler / ZeroOrderHold)

Measure MultiVibrator period vs CDL samplePeriod/period, OneShot pulse width, and whether shift is ignored.

| File | Check |
| --- | --- |
| `sample_trigger_2s.bog` | first pulse time, spacing ≈ 2 s, pulse width |
| `sampler_1s.bog` | latch updates on sample edges; AD quiet |
| `zoh_1s.bog` | same composition as Sampler |

```powershell
.\\rebuild_bog.ps1
```
""",
        encoding="utf-8",
    )
    _rebuild_ps1(folder, "Sampler / ZOH / SampleTrigger probes.")


def build_triggered_sampler() -> None:
    folder = ROOT / "wb-punchlist-w-triggered-sampler"
    doc = {
        "name": "triggered_sampler",
        "inputs": [
            {"name": "u", "type": "real", "default": 1.0},
            {"name": "trigger", "type": "boolean", "default": False},
        ],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "ts",
                "class": CDL + "Discrete.TriggeredSampler",
                "parameters": {"y_start": 0.0},
            }
        ],
        "connections": [
            {"from": "u", "to": "ts.u"},
            {"from": "trigger", "to": "ts.trigger"},
            {"from": "ts", "to": "y"},
        ],
    }
    folder.mkdir(exist_ok=True)
    _write_json(folder / "triggered_sampler.json", doc)
    _save(
        import_cdl_json(doc, policy="exploratory", dev_note=True, handle_base=0x10000),
        folder / "triggered_sampler.bog",
    )
    (folder / "README.md").write_text(
        """# TriggeredSampler

NumericLatch on rising trigger. Record y at enable (y_start / no sample at init), then after a rising trigger with u changed.

```powershell
.\\rebuild_bog.ps1
```
""",
        encoding="utf-8",
    )
    _rebuild_ps1(folder, "TriggeredSampler probe.")


def build_numericdelay_placeholders() -> None:
    folder = ROOT / "wb-punchlist-w-numericdelay"
    folder.mkdir(exist_ok=True)
    for stem, cls in (
        ("unit_delay", "Discrete.UnitDelay"),
        ("first_order_hold", "Discrete.FirstOrderHold"),
    ):
        doc = {
            "name": stem,
            "inputs": [{"name": "u", "type": "real", "default": 0.0}],
            "outputs": [{"name": "y", "type": "real"}],
            "blocks": [
                {
                    "id": "d",
                    "class": CDL + cls,
                    "parameters": {"samplePeriod": 1.0},
                }
            ],
            "connections": [{"from": "u", "to": "d.u"}, {"from": "d", "to": "y"}],
        }
        _write_json(folder / f"{stem}.json", doc)
        bases = {"unit_delay": 0x11000, "first_order_hold": 0x12000}
        _save(
            import_cdl_json(
                doc, policy="exploratory", dev_note=True, handle_base=bases[stem]
            ),
            folder / f"{stem}.bog",
        )
    (folder / "README.md").write_text(
        """# UnitDelay / FirstOrderHold (NumericDelay placeholders)

Confirm stock NumericDelay is a rate limiter, not sample-and-hold. samplePeriod is not exported.

| Check | Expect |
| --- | --- |
| Step u | out ramps by Max Step Size / Update Time — not a one-step hold |
| AD | quiet |

```powershell
.\\rebuild_bog.ps1
```
""",
        encoding="utf-8",
    )
    _rebuild_ps1(folder, "NumericDelay placeholder probes.")


def build_edge_change_latch() -> None:
    folder = ROOT / "wb-punchlist-w-edge-change-latch"
    folder.mkdir(exist_ok=True)
    specs = [
        (
            "edge",
            {
                "name": "edge",
                "inputs": [{"name": "u", "type": "boolean", "default": False}],
                "outputs": [{"name": "y", "type": "boolean"}],
                "blocks": [{"id": "e", "class": CDL + "Logical.Edge"}],
                "connections": [{"from": "u", "to": "e.u"}, {"from": "e", "to": "y"}],
            },
        ),
        (
            "change",
            {
                "name": "change",
                "inputs": [{"name": "u", "type": "boolean", "default": False}],
                "outputs": [{"name": "y", "type": "boolean"}],
                "blocks": [{"id": "c", "class": CDL + "Logical.Change"}],
                "connections": [{"from": "u", "to": "c.u"}, {"from": "c", "to": "y"}],
            },
        ),
        (
            "latch",
            {
                "name": "latch",
                "inputs": [
                    {"name": "u", "type": "boolean", "default": False},
                    {"name": "clr", "type": "boolean", "default": False},
                ],
                "outputs": [{"name": "y", "type": "boolean"}],
                "blocks": [{"id": "L", "class": CDL + "Logical.Latch"}],
                "connections": [
                    {"from": "u", "to": "L.u"},
                    {"from": "clr", "to": "L.clr"},
                    {"from": "L", "to": "y"},
                ],
            },
        ),
    ]
    bases = {"edge": 0x13000, "change": 0x14000, "latch": 0x15000}
    for stem, doc in specs:
        _write_json(folder / f"{stem}.json", doc)
        _save(
            import_cdl_json(
                doc, policy="exploratory", dev_note=True, handle_base=bases[stem]
            ),
            folder / f"{stem}.bog",
        )
    (folder / "README.md").write_text(
        """# Edge / Change / Latch (OneShot pulse width)

CDL edge() is one evaluation; stock OneShot lasts its time slot. Measure pulse width on y for Edge and Change; Latch set/clear with a short OneShot.

```powershell
.\\rebuild_bog.ps1
```
""",
        encoding="utf-8",
    )
    _rebuild_ps1(folder, "Edge/Change/Latch pulse probes.")


def build_pre_and_timer() -> None:
    folder = ROOT / "wb-punchlist-w-pre-timer"
    folder.mkdir(exist_ok=True)
    pre = {
        "name": "pre",
        "inputs": [{"name": "u", "type": "boolean", "default": True}],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [
            {
                "id": "p",
                "class": CDL + "Logical.Pre",
                "parameters": {"pre_u_start": False},
            }
        ],
        "connections": [{"from": "u", "to": "p.u"}, {"from": "p", "to": "y"}],
    }
    timer = {
        "name": "timer_passed",
        "inputs": [{"name": "u", "type": "boolean", "default": False}],
        "outputs": [{"name": "passed", "type": "boolean"}],
        "blocks": [
            {"id": "t", "class": CDL + "Logical.Timer", "parameters": {"t": 2.0}}
        ],
        "connections": [
            {"from": "u", "to": "t.u"},
            {"from": "t.passed", "to": "passed"},
        ],
    }
    bases = {"pre": 0x16000, "timer_passed": 0x17000}
    for stem, doc in (("pre", pre), ("timer_passed", timer)):
        _write_json(folder / f"{stem}.json", doc)
        _save(
            import_cdl_json(
                doc, policy="exploratory", dev_note=True, handle_base=bases[stem]
            ),
            folder / f"{stem}.bog",
        )
    (folder / "README.md").write_text(
        """# Pre + Timer (passed-only)

| File | Check |
| --- | --- |
| `pre.bog` | BooleanDelay; y at enable vs pre_u_start=false |
| `timer_passed.bog` | passed rises ~2 s after u true (stock BooleanDelay path) |

Wiring Timer.y forces cdlSim and will not save — not in this packet.

```powershell
.\\rebuild_bog.ps1
```
""",
        encoding="utf-8",
    )
    _rebuild_ps1(folder, "Pre and Timer passed probes.")


def build_psychrometrics() -> None:
    folder = ROOT / "wb-punchlist-w-psychrometrics"
    folder.mkdir(exist_ok=True)
    for stem, cls in (
        ("dewpoint", "Psychrometrics.DewPoint_TDryBulPhi"),
        ("enthalpy", "Psychrometrics.SpecificEnthalpy_TDryBulPhi"),
        ("wetbulb", "Psychrometrics.WetBulb_TDryBulPhi"),
    ):
        doc = {
            "name": stem,
            "inputs": [
                {"name": "TDryBul", "type": "real", "default": 298.15},
                {"name": "phi", "type": "real", "default": 0.5},
            ],
            "outputs": [{"name": "y", "type": "real"}],
            "blocks": [{"id": "p", "class": CDL + cls}],
            "connections": [
                {"from": "TDryBul", "to": "p.TDryBul"},
                {"from": "phi", "to": "p.phi"},
                {"from": "p", "to": "y"},
            ],
        }
        bases = {"dewpoint": 0x18000, "enthalpy": 0x19000, "wetbulb": 0x1A000}
        _write_json(folder / f"{stem}.json", doc)
        _save(
            import_cdl_json(
                doc, policy="exploratory", dev_note=True, handle_base=bases[stem]
            ),
            folder / f"{stem}.bog",
        )
    (folder / "README.md").write_text(
        """# Psychrometrics (stock Psychrometric stand-in)

Archive carries kitControl Psychrometric; offline uses CDL algorithms. Record AD quiet and whether station values match hand calc / CDL reference at TDryBul=298.15 K, phi=0.5.

```powershell
.\\rebuild_bog.ps1
```
""",
        encoding="utf-8",
    )
    _rebuild_ps1(folder, "Psychrometric stand-in probes.")


def build_derivative_hysteresis_slew() -> None:
    folder = ROOT / "wb-punchlist-w-derivative-hysteresis-slew"
    folder.mkdir(exist_ok=True)
    der = {
        "name": "derivative",
        "inputs": [{"name": "u", "type": "real", "default": 0.0}],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "d",
                "class": CDL + "Reals.Derivative",
                "parameters": {"k": 1.0, "T": 0.1},
            }
        ],
        "connections": [{"from": "u", "to": "d.u"}, {"from": "d", "to": "y"}],
    }
    hys = {
        "name": "hysteresis",
        "inputs": [{"name": "u", "type": "real", "default": 0.0}],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [
            {
                "id": "h",
                "class": CDL + "Reals.Hysteresis",
                "parameters": {"uLow": 0.0, "uHigh": 1.0, "pre_y_start": False},
            }
        ],
        "connections": [{"from": "u", "to": "h.u"}, {"from": "h", "to": "y"}],
    }
    slew = {
        "name": "limit_slew",
        "inputs": [{"name": "u", "type": "real", "default": 0.0}],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "s",
                "class": CDL + "Reals.LimitSlewRate",
                "parameters": {"raisingSlewRate": 1.0, "fallingSlewRate": -0.5, "Td": 0.1},
            }
        ],
        "connections": [{"from": "u", "to": "s.u"}, {"from": "s", "to": "y"}],
    }
    thr = {
        "name": "greater_threshold_h",
        "inputs": [{"name": "u", "type": "real", "default": 0.0}],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [
            {
                "id": "g",
                "class": CDL + "Reals.GreaterThreshold",
                "parameters": {"t": 2.0, "h": 1.0},
            }
        ],
        "connections": [{"from": "u", "to": "g.u"}, {"from": "g", "to": "y"}],
    }
    bases = {
        "derivative": 0x1B000,
        "hysteresis": 0x1C000,
        "limit_slew": 0x1D000,
        "greater_threshold_h": 0x1E000,
    }
    for stem, doc in (
        ("derivative", der),
        ("hysteresis", hys),
        ("limit_slew", slew),
        ("greater_threshold_h", thr),
    ):
        _write_json(folder / f"{stem}.json", doc)
        _save(
            import_cdl_json(
                doc, policy="exploratory", dev_note=True, handle_base=bases[stem]
            ),
            folder / f"{stem}.bog",
        )
    (folder / "README.md").write_text(
        """# Derivative / Hysteresis / LimitSlewRate / GreaterThreshold(h>0)

| File | Check |
| --- | --- |
| `derivative.bog` | stock Derivative vs CDL k*T filter — note divergence |
| `hysteresis.bog` | set above uHigh, hold until below uLow; start false |
| `limit_slew.bog` | rising 1/s, falling 0.5/s vs NumericDelay |
| `greater_threshold_h.bog` | hysteresis band around t=2, h=1 |

```powershell
.\\rebuild_bog.ps1
```
""",
        encoding="utf-8",
    )
    _rebuild_ps1(folder, "Derivative/Hysteresis/Slew/Threshold probes.")


def build_pid_with_reset() -> None:
    folder = ROOT / "wb-punchlist-w-pid-with-reset"
    folder.mkdir(exist_ok=True)
    doc = {
        "name": "pid_with_reset",
        "inputs": [
            {"name": "u_s", "type": "real", "default": 15.0},
            {"name": "u_m", "type": "real", "default": 10.0},
            {"name": "trigger", "type": "boolean", "default": False},
        ],
        "outputs": [{"name": "y", "type": "real"}],
        "blocks": [
            {
                "id": "pid",
                "class": CDL + "Reals.PIDWithReset",
                "parameters": {
                    "controllerType": "PI",
                    "k": 1.0,
                    "Ti": 60.0,
                    "y_reset": 0.25,
                },
            }
        ],
        "connections": [
            {"from": "u_s", "to": "pid.u_s"},
            {"from": "u_m", "to": "pid.u_m"},
            {"from": "trigger", "to": "pid.trigger"},
            {"from": "pid", "to": "y"},
        ],
    }
    _write_json(folder / "pid_with_reset.json", doc)
    _save(
        import_cdl_json(doc, policy="exploratory", dev_note=True, handle_base=0x1F000),
        folder / "pid_with_reset.bog",
    )
    (folder / "README.md").write_text(
        """# PIDWithReset (y_reset vs ResetIntegral)

CDL rising trigger sets output to y_reset (0.25 here). Stock ResetIntegral clears integral to **0**. Confirm station behavior and whether any stock composition can hit 0.25.

```powershell
.\\rebuild_bog.ps1
```
""",
        encoding="utf-8",
    )
    _rebuild_ps1(folder, "PIDWithReset y_reset probe.")


def build_assert_decision() -> None:
    folder = ROOT / "wb-punchlist-w-assert-decision"
    folder.mkdir(exist_ok=True)
    (folder / "README.md").write_text(
        """# Utilities.Assert — product decision (no .bog)

Assert is never written to the archive. Commissioning refuses sequences that still list Assert.

**Decide and record:**
1. Keep refuse (safe) — current behavior.
2. Drop silently with a wire-sheet note — risk of silent missing checks.
3. Custom Niagara module that raises / alarms when u is false — needs module install.

No rebuild script; this packet is documentation only.
""",
        encoding="utf-8",
    )


PACKETS = {
    "wb-punchlist-w-truedelay-oneshot-overlap": build_truedelay_oneshot_overlap,
    "wb-punchlist-w-truedelay-coldstart": build_truedelay_coldstart,
    "wb-punchlist-w-ramp": build_ramp,
    "wb-punchlist-w-pid-td": build_pid_td,
    "wb-punchlist-w-pid-with-reset": build_pid_with_reset,
    "wb-punchlist-w-sampletrigger": build_sampletrigger,
    "wb-punchlist-w-sampler-family": build_sampler_family,
    "wb-punchlist-w-triggered-sampler": build_triggered_sampler,
    "wb-punchlist-w-numericdelay": build_numericdelay_placeholders,
    "wb-punchlist-w-fallingedge": build_fallingedge,
    "wb-punchlist-w-edge-change-latch": build_edge_change_latch,
    "wb-punchlist-w-pre-timer": build_pre_and_timer,
    "wb-punchlist-w-modulo": build_modulo,
    "wb-punchlist-w-truefalsehold-startup": build_truefalsehold,
    "wb-punchlist-w-latch-leadlag": build_latch_leadlag,
    "wb-punchlist-w-psychrometrics": build_psychrometrics,
    "wb-punchlist-w-derivative-hysteresis-slew": build_derivative_hysteresis_slew,
    "wb-punchlist-w-assert-decision": build_assert_decision,
    "wb-punchlist-w-station-all": build_station_all,
}


def main(argv: list[str] | None = None) -> None:
    import argparse
    import sys

    # Ensure pybog repo root is importable for examples.station_checks
    if str(PYBOG) not in sys.path:
        sys.path.insert(0, str(PYBOG))
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from bogcheck_nre import add_bogcheck_args, maybe_bogcheck  # noqa: WPS433
    from handle_audit import audit_handle_collisions  # noqa: WPS433

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "-Packet",
        "--packet",
        dest="packet",
        default=None,
        help="Build only this folder name (default: all)",
    )
    add_bogcheck_args(ap)
    args = ap.parse_args(argv)
    names = [args.packet] if args.packet else list(PACKETS)
    built: list[Path] = []
    for name in names:
        if name not in PACKETS:
            raise SystemExit(f"unknown packet {name!r}; choose from {sorted(PACKETS)}")
        # Resolve destination first so we wipe stale .bog before rebuild.
        folder = ROOT / name
        _clear_bogs(folder)
        print("===", name)
        PACKETS[name]()
        if not folder.is_dir():
            raise SystemExit(f"packet {name} did not create {folder}")
        built.append(folder)

    # AD-preflight: colliding h: inside one packet folder (the usual paste unit)
    # cause StatusNumeric != StatusBoolean / Source slot does not exist in AD.
    # Cross-packet overlaps are a warning — only paste one packet folder at a time
    # into BOG_TESTING, or clear the folder between packets.
    per_folder_fail = False
    for folder in built:
        if folder.is_dir() and any(folder.glob("*.bog")):
            if audit_handle_collisions([folder], label=f"HandleAudit {folder.name}"):
                per_folder_fail = True
    cross = audit_handle_collisions(built, label="HandleAudit (all packets this run)")
    if per_folder_fail or cross:
        raise SystemExit(
            "Handle collision — fix handle_base before Workbench paste. "
            "BogCheck can still PASS while Application Director fails. "
            "Paste one packet at a time only if you intentionally keep overlapping ranges."
        )

    code = maybe_bogcheck(built, mode=args.bogcheck, niagara_home=args.niagara_home)
    if code != 0:
        raise SystemExit(code)


if __name__ == "__main__":
    main()
