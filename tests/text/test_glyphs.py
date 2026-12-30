"""Reading typst's svg into nodes, and its path strings into paths."""

import numpy as np

from figasso.svg import Command
from figasso.text.glyphs import read_path
from figasso.text.typeset import typeset
from figasso.theme import Theme

M, L, C, Z = Command.MOVE, Command.LINE, Command.CUBIC, Command.CLOSE
FONTS = (Theme().font, Theme().math_font, Theme().preamble)  # the default fonts, with no preamble


def test_read_path_makes_relative_commands_absolute():
    # typst's leading move, then each relative command, with a second subpath starting from the first one's start
    path = read_path("M 0 0m 1 2l 1 0h 2v 1c 0 1 1 1 1 0Z m 1 1h 1Z")
    assert path.commands.tolist() == [M, L, L, L, C, C, C, Z, M, L, Z]
    np.testing.assert_allclose(
        path.vertices, [[1, 2], [2, 2], [4, 2], [4, 3], [4, 4], [5, 4], [5, 3], [1, 2], [2, 3], [3, 3], [2, 3]]
    )


def test_paint_set_in_markup_is_kept():
    # regression: only a glyph's fill was kept, and `#rrggbbaa` was passed on, which not every renderer reads
    shape = typeset('#text(stroke: 0.5pt + blue, fill: rgb("#ff000080"))[B]', 10.0, *FONTS)
    assert shape.nodes[0].attrs == {
        "fill": "#ff0000",
        "fill-opacity": "0.502",
        "stroke": "#0074d9",
        "stroke-width": "0.5",
        "stroke-linecap": "butt",
        "stroke-linejoin": "miter",
        "stroke-miterlimit": "4",
    }
