"""The page root, with the defs its children use written first."""

import xml.etree.ElementTree as ET

from figasso.geometry import Affine, Units
from figasso.svg import Emit, Rect, Svg


def test_page_size_and_defs_come_first():
    ctx = Emit(to_page=Affine(), units=Units(canvas=1, em=10), prefix="fig")
    ctx.define(ET.Element("linearGradient"))
    root = Svg(width=100, height=50.5, children=[Rect(x=0, y=0, width=1, height=1)]).emit(ctx)
    assert (root.attrib["width"], root.attrib["viewBox"]) == ("100pt", "0 0 100 50.5")
    assert [child.tag for child in root] == ["defs", "rect"]
