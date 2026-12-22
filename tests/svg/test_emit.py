"""Number format, defs, and paints written as values or css variables."""

import xml.etree.ElementTree as ET

from figasso.geometry import Affine, Units
from figasso.svg.emit import Emit, format_numbers
from figasso.svg.paint import paint_attrs
from figasso.theme import Color, Colors, Mix, Theme


class _Colors(Colors):
    signal = Color("#6ce4bd", dark="#5fd3c6")


def _ctx(**kwargs) -> Emit:
    return Emit(to_page=Affine(), units=Units(canvas=1, em=10), prefix="fig", **kwargs)


def test_numbers_round_without_trailing_zeros_or_negative_zero():
    assert format_numbers([100.0, 0.5, 1.236, -0.001], decimals=2).tolist() == ["100", "0.5", "1.24", "0"]


def test_identical_defs_share_one_prefixed_id():
    ctx = _ctx()
    first = ctx.define(ET.Element("linearGradient", x2="1"))
    second = ctx.define(ET.Element("linearGradient", x2="1"))
    assert first == second
    assert first.startswith("fig-linearGradient-")
    assert len(ctx.defs()) == 1


def test_named_color_is_a_css_variable_or_its_value():
    theme = Theme(colors=_Colors)
    assert paint_attrs("fill", _Colors.signal, _ctx(theme=theme, css_vars=True)) == {"fill": "var(--fig-signal)"}
    assert paint_attrs("fill", _Colors.signal, _ctx(theme=theme, color_set="dark")) == {"fill": "#5fd3c6"}


def test_mix_of_a_named_color_is_css_color_mix():
    ctx = _ctx(css_vars=True)
    assert paint_attrs("fill", Mix(Colors.fg, "#ff0000", 0.25), ctx) == {
        "fill": "color-mix(in oklab, var(--fig-fg), #ff0000 25%)"
    }


def test_translucent_literal_splits_alpha():
    assert paint_attrs("stroke", "#ff000080", _ctx()) == {"stroke": "#ff0000", "stroke-opacity": "0.5"}


def test_css_variables_go_in_style():
    element = Emit.element("rect", {"fill": "var(--fig-fg)", "width": "2"})
    assert element.attrib == {"width": "2", "style": "fill:var(--fig-fg)"}
