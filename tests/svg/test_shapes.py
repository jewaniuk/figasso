"""Shapes written through the y-flipping page map, and kept as their own elements under rotation."""

import pytest

from figasso.geometry import Affine, Units, deg
from figasso.svg import Circle, Emit, Image, Rect


def _ctx() -> Emit:
    # 2 pt per canvas unit, with the canvas origin at (10, 120) on the y-down page
    return Emit(to_page=Affine.translate(10, 120) @ Affine.scale(2, -2), units=Units(canvas=2, em=10), prefix="fig")


def test_rect_lands_on_the_page():
    attrs = Rect(x=1, y=2, width=3, height=4).emit(_ctx()).attrib
    assert {k: attrs[k] for k in ("x", "y", "width", "height")} == {"x": "12", "y": "108", "width": "6", "height": "8"}


def test_circle_lands_on_the_page():
    attrs = Circle(center=(1, 2), radius=1.5).emit(_ctx()).attrib
    assert {k: attrs[k] for k in ("cx", "cy", "r")} == {"cx": "12", "cy": "116", "r": "3"}


def test_rotated_rect_keeps_its_own_transform_and_exact_bounds():
    rect = Rect(x=0, y=0, width=2, height=1).transformed(Affine.rotate(90 * deg))
    attrs = rect.emit(_ctx()).attrib
    assert attrs["transform"] == "matrix(0 -1 -1 0 10 120)"
    assert attrs["vector-effect"] == "non-scaling-stroke"
    assert (attrs["width"], attrs["height"]) == ("4", "2")
    box = rect.bounds()
    assert (box.x0, box.y0, box.x1, box.y1) == pytest.approx((-1, 0, 0, 2))


def test_stretched_circle_becomes_an_ellipse():
    element = Circle(center=(0, 0), radius=1, transform=Affine.scale(2, 1)).emit(_ctx())
    assert element.tag == "ellipse"
    assert (element.attrib["rx"], element.attrib["ry"]) == ("4", "2")


def test_image_stays_upright_unless_mirrored(tmp_path):
    source = tmp_path / "a.png"
    source.write_bytes(b"png")
    upright = Image(source=source, x=1, y=2, width=3, height=4).emit(_ctx()).attrib
    assert "transform" not in upright
    assert {k: upright[k] for k in ("x", "y", "width", "height")} == {
        "x": "12",
        "y": "108",
        "width": "6",
        "height": "8",
    }
    mirrored = Image(source=source, x=1, y=2, width=3, height=4, transform=Affine.scale(-1, 1)).emit(_ctx())
    assert "transform" in mirrored.attrib


def test_image_is_embedded_unless_linked(tmp_path):
    source = tmp_path / "a.png"
    source.write_bytes(b"png")
    assert Image(source=source, x=0, y=0, width=1, height=1).emit(_ctx()).attrib["href"] == "data:image/png;base64,cG5n"
    linked = Image(source="a.png", x=0, y=0, width=1, height=1, embed=False).emit(_ctx())
    assert linked.attrib["href"] == "a.png"


def test_rotated_rect_with_negative_width_is_still_drawn():
    element = Rect(x=0, y=0, width=-2, height=1, transform=Affine.rotate(30 * deg)).emit(_ctx())
    assert not element.attrib["width"].startswith("-")
