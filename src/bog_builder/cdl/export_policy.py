"""Export policy: separate offline CDL behavior from what the ``.bog`` deploys.

PyBog emits stock Niagara blocks, but its offline simulator sometimes runs a
different algorithm for the same block (for example the official G36
``TimeSuppression`` while the wire sheet carries a ``GreaterThan``). Each
imported CDL block therefore gets an :class:`ExportDiagnostic` describing

- the Niagara **target** actually written to the archive,
- the **fidelity** of that target relative to the CDL block, and
- whether the finding **blocks** a commissioning export.

Two policies are available through :func:`bog_builder.cdl.import_cdl_json`:

``exploratory`` (default)
    Today's behavior. Every mappable block is emitted; diagnostics are
    attached to ``builder.export_diagnostics`` for review.
``commissioning``
    Raise :class:`CommissioningExportError` before an archive is produced if
    any block would deploy behavior that differs from the offline result, or
    if a parameter is dropped. The error lists every finding at once.

Fidelity is computed from the components the importer actually created for a
block instance, plus parameter checks on the concrete instance. A commissioning
export only refuses known differences; an accepted archive has not been shown
to behave like the CDL reference on a station. It is not evidence that a station behaves like the CDL
reference; see ``validation/README.md`` for the evidence levels.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from enum import Enum
from typing import TYPE_CHECKING, Any

from .mapping import lookup_cdl_mapping

if TYPE_CHECKING:
    from ..builder import BogFolderBuilder


class ExportPolicy(str, Enum):  # noqa: UP042 (StrEnum needs 3.11; 3.10 is supported)
    EXPLORATORY = "exploratory"
    COMMISSIONING = "commissioning"


class Fidelity(str, Enum):  # noqa: UP042 (StrEnum needs 3.11; 3.10 is supported)
    """How the exported Niagara blocks relate to the CDL block."""

    #: Stock blocks only, and the offline simulator evaluates those same blocks.
    STOCK = "stock"
    #: Stock blocks only, but offline replay seeds an initial condition the
    #: archive does not carry (for example ``y_start``).
    INITIAL_CONDITION = "initial_condition"
    #: The archive carries a stock stand-in; the offline result comes from a
    #: different (official CDL) algorithm.
    OFFLINE_SUBSTITUTE = "offline_substitute"
    #: No stock Niagara block exists in PyBog for this class; the block can
    #: only be simulated and :meth:`BogFolderBuilder.save` refuses it.
    SIMULATION_ONLY = "simulation_only"
    #: A parameter on this instance changes behavior but is not exported.
    DROPPED_PARAMETER = "dropped_parameter"
    #: Stock blocks whose runtime semantics are known to differ from CDL and
    #: have not been demonstrated equivalent.
    UNDEMONSTRATED = "undemonstrated"


@dataclass(frozen=True)
class ExportDiagnostic:
    block_id: str
    cdl_class: str
    niagara_target: str
    fidelity: Fidelity
    message: str
    blocking: bool

    def as_dict(self) -> dict[str, Any]:
        out = asdict(self)
        out["fidelity"] = self.fidelity.value
        return out

    def __str__(self) -> str:
        flag = "BLOCKING" if self.blocking else "note"
        return (
            f"[{flag}] {self.block_id} ({self.cdl_class.rsplit('.', 1)[-1]} -> "
            f"{self.niagara_target}): {self.fidelity.value}: {self.message}"
        )


class CommissioningExportError(ValueError):
    """Raised when a commissioning export would deliver a misleading archive."""

    def __init__(
        self,
        diagnostics: list[ExportDiagnostic],
        all_diagnostics: list[ExportDiagnostic] | None = None,
    ) -> None:
        #: Blocking findings only.
        self.diagnostics = diagnostics
        #: Every finding for the sequence, blocking or not.
        self.all_diagnostics = list(all_diagnostics) if all_diagnostics is not None else list(diagnostics)
        lines = "\n".join(f"  - {d}" for d in diagnostics)
        super().__init__(
            "Commissioning export rejected; the archive would not behave like the "
            f"offline CDL result:\n{lines}\n"
            "Use policy='exploratory' to emit anyway and review builder.export_diagnostics."
        )


_PID_CLASSES = frozenset(
    {
        "Buildings.Controls.OBC.CDL.Reals.PID",
        "Buildings.Controls.OBC.CDL.Reals.PIDWithReset",
        "Buildings.Controls.OBC.CDL.Reals.LimPID",
    }
)
# Parameters the PID installers write to LoopPoint, or check and flag below.
_PID_EXPORTED = frozenset(
    {"k", "Ti", "r", "yMax", "yMin", "reverseActing", "controllerType", "Td"}
)


def _truthy(value: Any) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in ("true", "1", "yes")
    return bool(value)


_PID_CONTROLLER_TYPES = frozenset({"P", "PI", "PD", "PID"})

_ADD_PARAMETER_CLASSES = frozenset(
    {
        "Buildings.Controls.OBC.CDL.Reals.AddParameter",
        "Buildings.Controls.OBC.CDL.Integers.AddParameter",
    }
)
_SOURCES_CONSTANT_CLASSES = frozenset(
    {
        "Buildings.Controls.OBC.CDL.Reals.Sources.Constant",
        "Buildings.Controls.OBC.CDL.Integers.Sources.Constant",
        "Buildings.Controls.OBC.CDL.Logical.Sources.Constant",
    }
)
_MULTISUM_CLASSES = frozenset(
    {
        "Buildings.Controls.OBC.CDL.Reals.MultiSum",
        "Buildings.Controls.OBC.CDL.Integers.MultiSum",
    }
)


def _parameter_findings(cdl_class: str, params: dict[str, Any]) -> list[str]:
    """Parameter-sensitive checks on one concrete block instance."""
    findings: list[str] = []
    if cdl_class in _PID_CLASSES:
        # Upstream CDL default is SimpleController.PI when the field is omitted.
        ctype = str(params.get("controllerType", "PI")).rsplit(".", 1)[-1] or "PI"
        td = float(params["Td"]) if params.get("Td") is not None else 0.0
        if ctype not in _PID_CONTROLLER_TYPES:
            findings.append(
                f"controllerType={ctype} is not exported: supported values are "
                f"{', '.join(sorted(_PID_CONTROLLER_TYPES))}"
            )
        elif ctype in ("PD", "PID"):
            findings.append(
                f"derivative action (controllerType={ctype}, Td={td}) is not "
                "exported: LoopPoint derivativeConstant scaling has not been demonstrated "
                "against CDL Td, so the archive would run as PI"
            )
        elif ctype == "P":
            findings.append(
                "controllerType=P is not exported: LoopPoint keeps its integral term"
            )
        # PI with a nonzero Td leaves the derivative branch inactive; do not block.
        ignored = sorted(set(params) - _PID_EXPORTED)
        if ignored:
            findings.append(f"parameters not exported: {', '.join(ignored)}")
    if cdl_class == "Buildings.Controls.OBC.CDL.Reals.PIDWithReset":
        findings.append(
            "trigger/y_reset are not exported: CDL resets the controller output to "
            "y_reset on a rising trigger; LoopPoint's ResetIntegral action (linked "
            "and station-checked on pid_reset) clears the integral to zero, so the "
            "archive never matches CDL reset-to-y_reset"
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Logical.TrueFalseHold":
        findings.append(
            "start-up hold is not demonstrated: CDL opens a hold window at time zero "
            "(pre(y) = u); a OneShot fires on a false-to-true change of in, and a "
            "station start has not been shown to count as one"
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Reals.Line":
        for name, side in (("limitBelow", "below x1"), ("limitAbove", "above x2")):
            if not _truthy(params.get(name, True)):
                findings.append(
                    f"{name}=false is not exported: kitControl Reset always clamps the "
                    f"input, so y would hold f instead of extrapolating {side}"
                )
    if cdl_class == "Buildings.Controls.OBC.CDL.Logical.Pre" and _truthy(
        params.get("pre_u_start", False)
    ):
        findings.append(
            "pre_u_start=true is not exported: BooleanDelay out starts false on a station"
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Reals.Hysteresis":
        if "uLow" not in params or "uHigh" not in params:
            findings.append(
                "required parameters uLow/uHigh (thresholds) are missing: compose would "
                "invent 0.0/1.0 instead of the CDL deadband"
            )
        if _truthy(params.get("pre_y_start", False)):
            findings.append(
                "pre_y_start=true is not exported: the set/hold loop starts false on a "
                "station, so y would start false while uLow <= u <= uHigh instead of true"
            )
    if cdl_class == "Buildings.Controls.OBC.CDL.Logical.TrueDelay" and "delayTime" not in params:
        findings.append(
            "required parameter delayTime is missing: the archive would use a zero-second "
            "BooleanDelay instead of the CDL on-delay"
        )
    # Required CDL parameters that silently defaulted would ship a wrong archive.
    if cdl_class == "Buildings.Controls.OBC.CDL.Reals.MultiplyByParameter":
        if "k" not in params:
            findings.append(
                "required parameter k is missing: the archive would use gain 1.0 instead of "
                "the CDL coefficient"
            )
        else:
            try:
                k_val = float(params["k"])
            except (TypeError, ValueError):
                k_val = float("nan")
            if not math.isfinite(k_val):
                findings.append(
                    "parameter k is nonfinite (nan/inf): commissioning refuses a nonfinite "
                    "gain that would serialize into the archive"
                )
    if cdl_class in _ADD_PARAMETER_CLASSES and "p" not in params:
        findings.append(
            "required parameter p is missing: the archive would add 0.0 instead of the "
            "CDL offset"
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Reals.Round" and "n" not in params:
        findings.append(
            "required parameter n is missing: compose would use n=0 (truncation scale) "
            "instead of the CDL digit count"
        )
    if cdl_class in _SOURCES_CONSTANT_CLASSES and "k" not in params:
        findings.append(
            "required parameter k is missing: the importer would invent 0 / false instead "
            "of the CDL constant"
        )
    if cdl_class == "Buildings.Controls.OBC.CDL.Reals.Limiter":
        if "uMin" not in params or "uMax" not in params:
            findings.append(
                "required parameters uMin/uMax are missing: stock Maximum/Minimum would use "
                "default limits instead of the CDL clamp"
            )
        else:
            try:
                u_min = float(params["uMin"])
                u_max = float(params["uMax"])
            except (TypeError, ValueError):
                u_min = float("nan")
                u_max = float("nan")
            if not math.isfinite(u_min) or not math.isfinite(u_max):
                findings.append(
                    "uMin/uMax must be finite: non-numeric or non-finite limits would "
                    "serialize into the archive as NaN"
                )
            elif u_max < u_min:
                findings.append(
                    f"uMax ({u_max}) < uMin ({u_min}) violates required ordering: "
                    "CDL Limiter requires uMax >= uMin"
                )
    if cdl_class in _MULTISUM_CLASSES:
        if "nin" in params:
            nin = int(params["nin"])
        elif isinstance(params.get("k"), list):
            nin = len(params["k"])
        elif "k" not in params:
            nin = 0  # v14 CDL default (zero-width sum → y = 0)
        else:
            nin = 1  # scalar k without nin matches install_multisum
        k = params.get("k", 1.0)
        if isinstance(k, list) and len(k) != nin:
            findings.append(
                f"k length {len(k)} does not match nin={nin}: the coefficient vector must "
                "have the same length as nin (compose would pad silently)"
            )
    if cdl_class == "Buildings.Controls.OBC.CDL.Reals.MatrixGain" and (
        "K" not in params and "k" not in params
    ):
        findings.append(
            "required parameter K is missing: v14 default is the 2x2 identity; omitting K "
            "must not invent a 1x1 gain"
        )
    return findings


# LoopPoint PI lowering left undemonstrated until 2026-12-12 station checks
# (pid_scaling reverse/limits + pid_reset). Still blocked when Td/PD/PID or
# PIDWithReset trigger via _parameter_findings. Anti-windup and execute-time
# vs continuous CDL remain documented caveats, not commissioning blocks.
_UNDEMONSTRATED: dict[str, str] = {}

_NUMERIC_DELAY_IS_NOT_A_SAMPLER = (
    "samplePeriod is not exported, and the kitControl guide describes NumericDelay as a "
    "soft ramp that moves out toward in by Max Step Size every Update Time; it does not "
    "sample and hold"
)
# CDL classes whose stock stand-in is known not to be the same operation, or
# (Modulo) has not been verified to be.
_UNDEMONSTRATED_CLASSES = {
    "Buildings.Controls.OBC.CDL.Discrete.UnitDelay": _NUMERIC_DELAY_IS_NOT_A_SAMPLER,
    "Buildings.Controls.OBC.CDL.Discrete.FirstOrderHold": _NUMERIC_DELAY_IS_NOT_A_SAMPLER,
    "Buildings.Controls.OBC.CDL.Reals.Modulo": (
        "CDL mod(u1, u2) takes the sign of u2; the kitControl guide documents Modulus "
        "as the remainder of inA / inB for integer inputs and does not give the sign "
        "of the result for a negative operand"
    ),
    "Buildings.Controls.OBC.CDL.Reals.Ramp": (
        "NumericDelay keeps moving toward u while active is false, so y does not "
        "restart from u when active rises as the CDL block does; fallingSlewRate and "
        "Td are not exported, and the Update Time step has not been compared with "
        "the CDL ramp on a station"
    ),
}

# Stock defaults that an initial-condition sim property may silently assume.
_STOCK_INITIAL_DEFAULTS: dict[str, Any] = {"out": 0.0, "pre_in": False, "pre_out": False}


def diagnose_block(
    builder: BogFolderBuilder,
    block_id: str,
    cdl_class: str,
    params: dict[str, Any],
    components: list[str],
) -> list[ExportDiagnostic]:
    """Diagnostics for one imported block.

    ``components`` are the names the installer created for this block
    instance (the importer records them), so a block id that happens to be a
    prefix of another block's id cannot pull that block's findings in.
    """
    comps = [n for n in components if n in builder._components]
    types = {n: builder._components[n]["type"] for n in comps}
    sim_types = getattr(builder, "_sim_types", {})
    sim_props = getattr(builder, "_sim_properties", {})
    main_type = types.get(block_id) or next(iter(sorted(set(types.values()))), "?")
    target = main_type if len(set(types.values())) <= 1 else (
        f"{main_type} + {len(comps) - 1} helper block(s)"
    )
    mapping = lookup_cdl_mapping(cdl_class)
    note = mapping.notes if mapping else ""
    out: list[ExportDiagnostic] = []

    def add(fid: Fidelity, msg: str, blocking: bool) -> None:
        out.append(ExportDiagnostic(block_id, cdl_class, target, fid, msg, blocking))

    sim_only = sorted({t for t in types.values() if t.startswith("cdlSim:")})
    if sim_only:
        add(
            Fidelity.SIMULATION_ONLY,
            f"no stock Niagara block for {', '.join(sim_only)}; offline replay only",
            True,
        )
    substituted = sorted(n for n in comps if n in sim_types)
    if substituted:
        algo = ", ".join(sorted({sim_types[n] for n in substituted}))
        add(
            Fidelity.OFFLINE_SUBSTITUTE,
            f"archive carries {', '.join(types[n] for n in substituted)}; offline results "
            f"come from {algo}. {note}".strip(),
            True,
        )
    for finding in _parameter_findings(cdl_class, params):
        add(Fidelity.DROPPED_PARAMETER, finding, True)
    for n in comps:
        if types[n] in _UNDEMONSTRATED:
            add(Fidelity.UNDEMONSTRATED, _UNDEMONSTRATED[types[n]], True)
            break
    if cdl_class in _UNDEMONSTRATED_CLASSES:
        add(Fidelity.UNDEMONSTRATED, _UNDEMONSTRATED_CLASSES[cdl_class], True)
    seeded = {n: sim_props[n] for n in comps if n in sim_props and n not in sim_types}
    for n, props in sorted(seeded.items()):
        nondefault = {
            k: v for k, v in props.items()
            if k in _STOCK_INITIAL_DEFAULTS and v != _STOCK_INITIAL_DEFAULTS[k]
        }
        assumed = ", ".join(f"{k}={v}" for k, v in sorted(props.items()))
        add(
            Fidelity.INITIAL_CONDITION,
            f"offline replay assumes {assumed} on {n}; the archive does not carry it"
            + ("" if not nondefault else " and it differs from the stock default"),
            bool(nondefault),
        )
    if not out:
        add(Fidelity.STOCK, note or "stock blocks; offline replay evaluates the same blocks", False)
    return out


def blocking(diagnostics: list[ExportDiagnostic]) -> list[ExportDiagnostic]:
    return [d for d in diagnostics if d.blocking]
