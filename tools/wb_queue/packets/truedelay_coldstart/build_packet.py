"""Build TrueDelay delayOnInit=false cold-start probe bogs.

Stock BooleanDelay alone delays a true-at-start input (confirmed 2026-12-12).
CDL with delayOnInit=false passes that initial true immediately. This packet
adds a station-start OneShot + hold that ORs with BooleanDelay so Ben can
compare both sheets on the same station.
"""

from __future__ import annotations

import json
from pathlib import Path

from bog_builder import BogFolderBuilder
from bog_builder.bog_inspect import assert_valid_bog
from bog_builder.cdl import import_cdl_json

HERE = Path(__file__).resolve().parent
DELAY_S = 2.0
DELAY_MS = 2000


def _stock_boolean_delay() -> BogFolderBuilder:
    """Current pybog lowering: single BooleanDelay (reference / control)."""
    doc = {
        "name": "true_delay_stock_delayOnInit_false",
        "inputs": [{"name": "u", "type": "boolean", "default": True}],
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
    (HERE / "true_delay_stock_delayOnInit_false.json").write_text(
        json.dumps(doc, indent=2) + "\n", encoding="utf-8"
    )
    # 0x23000+ — disjoint from active punchlists and oneshot-overlap packet
    return import_cdl_json(doc, policy="exploratory", dev_note=True, handle_base=0x23000)


def _coldstart_bypass() -> BogFolderBuilder:
    """Probe: Or(BooleanDelay(u), init_hold) with station-start OneShot.

    init_hold = Or(And(OneShot(BooleanConst(true)), u), And(init_hold, u))

    If folder enable fires the OneShot while u is already true, y goes true
    immediately (CDL delayOnInit=false). Later rising edges still wait On Delay.
    """
    b = BogFolderBuilder("true_delay_coldstart_bypass", handle_base=0x24000)
    b.add_boolean_writable("u", default_value=True)
    b.add_boolean_writable("y", default_value=False)

    b.add_boolean_const("start_const", value=True)
    b.add_one_shot("start_shot")
    b.add_and("set_init")
    b.add_and("hold_and")
    b.add_or("init_hold")
    b.add_boolean_delay("td", on_delay=DELAY_MS, off_delay=0)
    b.add_or("y_or")

    # start_const → OneShot; And with u to arm only when u true at the pulse
    b.add_link("start_const", "out", "start_shot", "in")
    b.add_link("start_shot", "out", "set_init", "inA")
    b.add_link("u", "out", "set_init", "inB")
    # init_hold = Or(set_init, And(init_hold, u))
    b.add_link("set_init", "out", "init_hold", "inA")
    b.add_link("init_hold", "out", "hold_and", "inA")
    b.add_link("u", "out", "hold_and", "inB")
    b.add_link("hold_and", "out", "init_hold", "inB")
    # delayed path + OR to y
    b.add_link("u", "out", "td", "in")
    b.add_link("td", "out", "y_or", "inA")
    b.add_link("init_hold", "out", "y_or", "inB")
    b.add_link("y_or", "out", "y", "in16")

    b.set_text_note(
        "true_delay_coldstart_bypass: PROBE for CDL TrueDelay delayOnInit=false\n\n"
        "Composition: y = Or(BooleanDelay(u, On=2s Off=0), init_hold)\n"
        "init_hold = Or(And(OneShot(BooleanConst true), u), And(init_hold, u))\n\n"
        "CDL wants: u true at t=0 -> y true immediately; later rises delay 2 s; "
        "falling edge clears immediately.\n\n"
        "Compare with true_delay_stock_delayOnInit_false.bog (BooleanDelay alone).\n"
        "If stock delays ~2 s on cold start with u held true, and this bypass goes "
        "true immediately, the composition is a candidate lowering."
    )
    return b


def main() -> None:
    stock = _stock_boolean_delay()
    stock_path = HERE / "true_delay_stock_delayOnInit_false.bog"
    stock.save(str(stock_path))
    assert_valid_bog(stock_path)
    print("wrote", stock_path.name)

    bypass = _coldstart_bypass()
    bypass_path = HERE / "true_delay_coldstart_bypass.bog"
    bypass.save(str(bypass_path))
    assert_valid_bog(bypass_path)
    print("wrote", bypass_path.name)


if __name__ == "__main__":
    main()
