"""Text nodes written as svg, sharing their glyphs through the defs."""

from figasso.geometry import Affine, Units
from figasso.svg import Emit, Svg
from figasso.text import Text


def test_a_glyph_in_two_labels_is_one_def():
    ctx = Emit(to_page=Affine.flip_y(100), units=Units(canvas=1, em=10), prefix="fig")
    root = Svg(width=100, height=100, children=[Text("x", at=(10, 10)), Text("x", at=(50, 50))]).emit(ctx)
    defs = root.find("defs")
    assert defs is not None and len(defs) == 1
    assert [use.attrib["href"] for use in root.iter("use")] == [f"#{defs[0].attrib['id']}"] * 2
