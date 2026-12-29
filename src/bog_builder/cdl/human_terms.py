"""Plain-language CDL / Niagara terms for humans (agents use these in chat).

Internal APIs keep identifiers such as ``offline_only`` and ``Fidelity.SIMULATION_ONLY``.
"""

from __future__ import annotations

GLOSSARY_DOC = "docs/cdl-kitcontrol-glossary.md"

SIMULATION_ONLY_DEFINITION = (
    "Simulation-only: runs in OpenModelica and pybog's Python CDL simulator, but has "
    "no equivalent stock Niagara kitControl block, so it will not behave as designed "
    "on ANY Niagara station (laptop/soft station or JACE)."
)

EXACT_DEFINITION = (
    "Exact: the stock kitControl lowering matches the CDL block for the same inputs "
    "under pybog's documented semantics."
)

APPROXIMATE_DEFINITION = (
    "Approximate: a stock kitControl block stands in for the CDL block; timing or "
    "numeric behavior may differ on a Niagara station (see the DevNote and export "
    "diagnostics)."
)

# Headless pybog checks — not "offline" as in disconnected from HVAC.
HEADLESS_VALIDATION_NOTE = (
    "Headless validation (BogCheck decode, pybog build gates) is not a Niagara "
    "station test."
)


def simulation_only_classes_line(cdl_classes: list[str]) -> str:
    short = [c.rsplit(".", 1)[-1] if "." in c else c for c in cdl_classes]
    return f"{SIMULATION_ONLY_DEFINITION} Classes: {', '.join(short)}."


def approximate_classes_line(cdl_classes: list[str]) -> str:
    short = [c.rsplit(".", 1)[-1] if "." in c else c for c in cdl_classes]
    return f"{APPROXIMATE_DEFINITION} Classes: {', '.join(short)}."


def all_exact_stock_line() -> str:
    return (
        "CDL kitControl fidelity: every block instance uses exact stock kitControl "
        "mappings with no known stand-ins."
    )


def fidelity_label_for_export_diagnostic(fidelity_value: str) -> str:
    """Human label for a diagnostic ``fidelity`` enum value (chat / DevNote)."""
    mapping = {
        "stock": "exact stock kitControl",
        "initial_condition": "approximate (initial condition not on wiresheet)",
        "offline_substitute": "approximate (CDL algorithm vs stock on station)",
        "simulation_only": "simulation-only",
        "dropped_parameter": "approximate (parameter not exported)",
        "undemonstrated": "approximate (undemonstrated vs CDL on station)",
    }
    return mapping.get(fidelity_value, fidelity_value.replace("_", " "))