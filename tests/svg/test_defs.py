"""Gradients, patterns, clips, and symbols, each written once in the defs and referenced."""

import pytest

from figasso.geometry import Affine, Units, deg, pt
from figasso.svg import Circle, Emit, Group, LinearGradient, Pattern, Rect, Svg, Symbol, Use
from figasso.theme import Colors


def _ctx(**kwargs) -> Emit:
    # 2 pt per canvas unit, with the canvas origin at (10, 120) on the y-down page
    page = Affine.translate(10, 120) @ Affine.scale(2, -2)
    return Emit(to_page=page, units=Units(canvas=2, em=10), prefix="fig", **kwargs)


def test_identical_gradients_share_one_def():
    glow = [(0, Colors.fg), (1, "#ff000080")]
    rects = [
        Rect(x=i, y=0, width=1, height=1, fill=LinearGradient(start=(0, 0), end=(4, 0), stops=glow)) for i in range(2)
    ]
    ctx = _ctx()
    root = Svg(width=100, height=100, children=list(rects)).emit(ctx)
    defs = root.find("defs")
    assert defs is not None and len(defs) == 1
    gradient = defs[0]
    assert gradient.attrib["id"].startswith("fig-linearGradient-")
    assert {k: gradient.attrib[k] for k in ("x1", "y1", "x2", "y2")} == {
        "x1": "10",
        "y1": "120",
        "x2": "18",
        "y2": "120",
    }
    assert [stop.attrib for stop in gradient] == [
        {"offset": "0", "stop-color": "#000000"},
        {"offset": "1", "stop-color": "#ff0000", "stop-opacity": "0.5"},
    ]
    assert root[1].attrib["fill"] == root[2].attrib["fill"] == f"url(#{gradient.attrib['id']})"


def test_gradient_on_a_rotated_rect_undoes_its_frame():
    rect = Rect(x=0, y=0, width=1, height=1, fill=LinearGradient(start=(0, 0), end=(1, 0), stops=[(0, "#000000")]))
    ctx = _ctx()
    rect.transformed(Affine.rotate(30 * deg)).emit(ctx)
    assert "gradientTransform" in ctx.defs()[0].attrib


def test_named_stop_color_is_a_css_variable():
    ctx = _ctx(css_vars=True)
    LinearGradient(start=(0, 0), end=(1, 0), stops=[(0, Colors.fg)]).define(ctx, None)
    assert ctx.defs()[0][0].attrib == {"offset": "0", "style": "stop-color:var(--fig-fg)"}


def test_clipped_group_references_its_clip_and_cuts_its_bounds():
    group = Group(children=[Rect(x=0, y=0, width=4, height=4)], clip=Circle(center=(0, 0), radius=1))
    ctx = _ctx()
    element = group.emit(ctx)
    (clip,) = ctx.defs()
    assert (clip.tag, clip[0].tag) == ("clipPath", "circle")
    assert element.attrib["clip-path"] == f"url(#{clip.attrib['id']})"
    box = group.bounds()
    assert box is not None
    assert (box.x0, box.y0, box.x1, box.y1) == pytest.approx((0, 0, 1, 1))


def test_use_places_a_fixed_size_symbol_at_a_point():
    dot = Symbol(children=[Circle(center=(0, 0), radius=1.5)], unit=2 * pt)
    use = Use(symbol=dot, at=(1, 2)).transformed(Affine.scale(3))
    ctx = _ctx()
    element = use.emit(ctx)
    (symbol,) = ctx.defs()
    assert symbol[0].attrib["r"] == "3"  # 1.5 units of 2 pt, whatever the transform
    assert (element.attrib["x"], element.attrib["y"]) == ("16", "108")
    assert element.attrib["href"] == f"#{symbol.attrib['id']}"


def test_pattern_tile_draws_relative_to_its_corner():
    hatch = Pattern(children=[Rect(x=0, y=0, width=1, height=1)], width=2, height=2)
    ctx = _ctx()
    Rect(x=0, y=0, width=4, height=4, fill=hatch).emit(ctx)
    (pattern,) = ctx.defs()
    assert {k: pattern.attrib[k] for k in ("x", "y", "width", "height")} == {
        "x": "10",
        "y": "116",
        "width": "4",
        "height": "4",
    }
    assert (pattern[0].attrib["x"], pattern[0].attrib["y"]) == ("0", "2")
