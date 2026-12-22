"""Baked and live group transforms, links, and the title and description any element carries."""

import pytest

from figasso.geometry import Affine, Units, deg
from figasso.svg import Emit, Group, Link, Rect


def _ctx() -> Emit:
    # 2 pt per canvas unit, with the canvas origin at (10, 120) on the y-down page
    return Emit(to_page=Affine.translate(10, 120) @ Affine.scale(2, -2), units=Units(canvas=2, em=10), prefix="fig")


def test_baked_group_moves_its_children_and_bounds():
    group = Group(children=[Rect(x=0, y=0, width=1, height=1)], transform=Affine.translate(1, 2))
    element = group.emit(_ctx())
    assert "transform" not in element.attrib
    assert (element[0].attrib["x"], element[0].attrib["y"]) == ("12", "114")
    box = group.bounds()
    assert box is not None
    assert (box.x0, box.y0, box.x1, box.y1) == pytest.approx((1, 2, 2, 3))


def test_live_group_writes_the_conjugated_matrix():
    # a quarter turn about the canvas origin, which sits at (10, 120) on the page and turns clockwise there
    group = Group(children=[Rect(x=0, y=0, width=1, height=1)], transform=Affine.rotate(90 * deg), live=True)
    element = group.emit(_ctx())
    assert element.attrib["transform"] == "matrix(0 -1 1 0 -110 130)"
    assert (element[0].attrib["x"], element[0].attrib["y"]) == ("10", "118")


def test_link_wraps_its_children():
    element = Link(href="https://example.com", children=[Rect(x=0, y=0, width=1, height=1)]).emit(_ctx())
    assert (element.tag, element.attrib["href"], element[0].tag) == ("a", "https://example.com", "rect")


def test_title_and_desc_come_first_with_the_id():
    element = Rect(x=0, y=0, width=1, height=1, id="pump", title="pump", desc="pump laser").emit(_ctx())
    assert [child.tag for child in element] == ["title", "desc"]
    assert next(iter(element.attrib)) == "id"
    assert element.attrib["id"] == "fig-pump"


def test_link_to_an_element_gets_the_prefix():
    element = Link(href="#a", children=[Rect(x=0, y=0, width=1, height=1)]).emit(_ctx())
    assert element.attrib["href"] == "#fig-a"
