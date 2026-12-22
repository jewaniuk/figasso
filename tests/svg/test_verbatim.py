"""Escape hatches: attributes written as given, and plain svg placed on the canvas."""

import xml.etree.ElementTree as ET

from figasso.geometry import Affine, Box, Units
from figasso.svg import Element, Emit, Group, Path, Rect, Svg, Verbatim
from figasso.theme import Colors


def _ctx(**kwargs) -> Emit:
    # 2 pt per canvas unit, with the canvas origin at (10, 120) on the y-down page
    page = Affine.translate(10, 120) @ Affine.scale(2, -2)
    return Emit(to_page=page, units=Units(canvas=2, em=10), prefix="fig", **kwargs)


def test_attrs_override_a_css_variable_color():
    rect = Rect(x=0, y=0, width=1, height=1, fill=Colors.fg, attrs={"fill": "red", "opacity": "0.5"})
    element = rect.emit(_ctx(css_vars=True))
    assert element.attrib["fill"] == "red"
    assert element.attrib["opacity"] == "0.5"
    assert "style" not in element.attrib


def test_hand_written_marker_is_defined_once_and_referenced_with_the_prefix():
    marker = Element("marker", {"id": "arrow", "orient": "auto"}, [Element("path", {"d": "M0 0 L4 2 L0 4 z"})])
    line = Path(attrs={"marker-end": "url(#arrow)"}).move_to(0, 0).line_to(1, 0)
    group = Group(children=[Verbatim(defs=[marker]), line, Verbatim(defs=[marker])])
    assert group.bounds() == Box(0, 0, 1, 0)  # the defs draw nothing
    root = Svg(width=100, height=100, children=[group]).emit(_ctx())
    defs = root.find("defs")
    assert defs is not None and [d.attrib["id"] for d in defs] == ["fig-arrow"]
    assert root[1][1].attrib["marker-end"] == "url(#fig-arrow)"


def test_verbatim_stretches_its_view_to_its_box():
    label = Element("text", {"x": "0", "y": "5", "font-size": "5"}, ["hi"])
    verbatim = Verbatim(content=[label], at=(1, 1), size=(2, 1), view=(0, 0, 10, 5))
    assert verbatim.bounds() == Box(1, 1, 3, 2)
    element = verbatim.emit(_ctx())
    assert element.attrib["transform"] == "matrix(0.4 0 0 0.4 12 116)"  # the view's top left on the box's
    assert ET.tostring(element[0]) == b'<text x="0" y="5" font-size="5">hi</text>'


def test_parsed_markup_keeps_mixed_text_and_drops_the_namespace():
    markup = '<text xmlns="http://www.w3.org/2000/svg">a<tspan id="b">b</tspan>c</text>'
    element = Element.parse(markup).emit(_ctx())
    assert ET.tostring(element) == b'<text>a<tspan id="fig-b">b</tspan>c</text>'


def test_attrs_style_joins_the_style_the_element_writes():
    rect = Rect(x=0, y=0, width=1, height=1, fill=Colors.fg, attrs={"style": "opacity:0.5"})
    assert rect.emit(_ctx(css_vars=True)).attrib["style"] == "fill:var(--fig-fg);opacity:0.5"
