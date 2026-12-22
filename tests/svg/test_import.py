"""Reading an svg file into elements placed on the canvas."""

import xml.etree.ElementTree as ET

import pytest

from figasso.geometry import Affine, Box, Units
from figasso.svg import Element, Emit, Verbatim

DRAWING = """<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
     xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape"
     width="40mm" height="20mm" viewBox="0 0 40 20" fill="none" stroke="red">
  <metadata>made by hand</metadata>
  <inkscape:namedview pagecolor="#fff"/>
  <defs><circle id="dot" r="1"/></defs>
  <g id="body" inkscape:label="Layer 1"><use xlink:href="#dot" x="5" y="5"/></g>
</svg>"""


def _ctx() -> Emit:
    return Emit(to_page=Affine.flip_y(100), units=Units(canvas=1, em=10), prefix="fig")


def test_read_keeps_the_drawing_and_drops_metadata(tmp_path):
    path = tmp_path / "drawing.svg"
    path.write_text(DRAWING)
    verbatim = Verbatim.read(path, at=(1, 1), width=4)
    assert (verbatim.size, verbatim.view) == ((4, 2), (0, 0, 40, 20))  # the height follows the viewBox
    assert verbatim.bounds() == Box(1, 1, 5, 3)
    (body,) = verbatim.content  # the root becomes a group that keeps its paint
    assert body.attrs == {"fill": "none", "stroke": "red"}
    assert [child.tag for child in body.children if isinstance(child, Element)] == ["defs", "g"]
    group = verbatim.find("body")
    assert group is not None and group.attrs == {"id": "body"}  # the editor's label is gone
    element = verbatim.emit(_ctx())
    use = element.find("g/g/use")
    assert use is not None and ET.tostring(use) == b'<use href="#fig-dot" x="5" y="5" />'


def test_read_warns_about_style(tmp_path):
    path = tmp_path / "styled.svg"
    path.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><style>rect{fill:red}</style></svg>')
    with pytest.warns(UserWarning, match="style"):
        Verbatim.read(path, at=(0, 0), height=1)


def test_parse_keeps_xml_space():
    text = Element.parse('<text xml:space="preserve">a   b</text>')
    assert text.attrs == {"{http://www.w3.org/XML/1998/namespace}space": "preserve"}
