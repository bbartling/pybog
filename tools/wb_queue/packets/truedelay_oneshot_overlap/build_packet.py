"""TrueDelay cold-start hold while the startup OneShot is still high.

CDL delayOnInit=false only passes the value present at initialization.
The exported graph arms the bypass whenever u and the startup OneShot
overlap. A late rise during that pulse would skip On Delay — station-check it.

Default OneShot duration is lengthened to 5 s so the overlap is observable.
"""

from __future__ import annotations

from pathlib import Path

from bog_builder import BogFolderBuilder
from bog_builder.bog_inspect import assert_valid_bog
from bog_builder.cdl import import_cdl_json

HERE = Path(__file__).resolve().parent
DELAY_S = 2.0
SHOT_MS = 5000


def _from_cdl_u_false() -> BogFolderBuilder:
    """Current pybog lowering with u default false (late-rise case)."""
    doc = {
        "name": "true_delay_from_cdl_u_false",
        "inputs": [{"name": "u", "type": "boolean", "default": False}],
        "outputs": [{"name": "y", "type": "boolean"}],
        "blocks": [
            {
                "id": "td",
                "class": "Buildings.Controls.OBC.CDL.Logical.TrueDelay",
                "parameters": {"delayTime": DELAY_S, "delayOnInit": False},
            }
        ],
        "connections": [
            {"from": "u", "to": "td.u"},
            {"from": "td.y", "to": "y"},
        ],
    }
    # 0x20000+ — keep disjoint from active punchlists (ramp uses 0x6000..)
    return import_cdl_json(doc, policy="exploratory", dev_note=True, handle_base=0x20000)


def _probe_long_shot(*, u_default: bool, name: str, handle_base: int) -> BogFolderBuilder:
    """Same composition as the exporter, with a 5 s OneShot and shot.out monitored."""
    b = BogFolderBuilder(name, handle_base=handle_base)
    b.add_boolean_writable("u", default_value=u_default)
    b.add_boolean_writable("y", default_value=False)
    b.add_boolean_writable("out_shot", default_value=False)
    b.add_boolean_writable("out_delayed", default_value=False)
    b.add_boolean_writable("out_hold", default_value=False)

    b.add_boolean_const("start_const", value=True)
    b.add_one_shot("start_shot", properties={"time": SHOT_MS})
    b.add_and("set_init")
    b.add_and("hold_and")
    b.add_or("init_hold")
    b.add_boolean_delay("td", on_delay=int(DELAY_S * 1000), off_delay=0)
    b.add_or("y_or")

    b.add_link("start_const", "out", "start_shot", "in")
    b.add_link("start_shot", "out", "set_init", "inA")
    b.add_link("u", "out", "set_init", "inB")
    b.add_link("set_init", "out", "init_hold", "inA")
    b.add_link("init_hold", "out", "hold_and", "inA")
    b.add_link("u", "out", "hold_and", "inB")
    b.add_link("hold_and", "out", "init_hold", "inB")
    b.add_link("u", "out", "td", "in")
    b.add_link("td", "out", "y_or", "inA")
    b.add_link("init_hold", "out", "y_or", "inB")
    b.add_link("y_or", "out", "y", "in16")
    b.add_link("start_shot", "out", "out_shot", "in16")
    b.add_link("td", "out", "out_delayed", "in16")
    b.add_link("init_hold", "out", "out_hold", "in16")

    b.set_text_note(
        f"{name}: TrueDelay delayOnInit=false overlap probe\n\n"
        f"OneShot time={SHOT_MS} ms (lengthened). On Delay={DELAY_S}s.\n"
        "CDL: only the value at initialization may pass immediately.\n"
        "If u rises while out_shot is still true, y must NOT go true until "
        f"~{DELAY_S}s later (out_delayed). Immediate y during the shot is a miss.\n"
        "Also check: u true at enable -> y immediate; fall clears; second rise delays."
    )
    return b


def main() -> None:
    cases = [
        (_from_cdl_u_false(), HERE / "true_delay_from_cdl_u_false.bog"),
        (
            _probe_long_shot(
                u_default=False, name="true_delay_overlap_u_false", handle_base=0x21000
            ),
            HERE / "true_delay_overlap_u_false.bog",
        ),
        (
            _probe_long_shot(
                u_default=True, name="true_delay_overlap_u_true", handle_base=0x22000
            ),
            HERE / "true_delay_overlap_u_true.bog",
        ),
    ]
    for builder, path in cases:
        builder.save(str(path))
        assert_valid_bog(path)
        print("wrote", path.name)


if __name__ == "__main__":
    main()
