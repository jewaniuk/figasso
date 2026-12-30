"""Typesetting markup into a box whose metrics hold for plain text and tall math alike."""

import pytest

from figasso.svg import Use
from figasso.text.typeset import typeset
from figasso.theme import Theme

FONTS = (Theme().font, Theme().math_font, Theme().preamble)  # the default fonts, with no preamble


def test_plain_strings_share_a_box():
    shapes = [typeset(markup, 10.0, *FONTS) for markup in ("Ax", "Number of photons", "gyp")]
    assert len({(shape.top, shape.bottom) for shape in shapes}) == 1
    assert shapes[0].bottom < 0 < shapes[0].cap < shapes[0].top


def test_tall_math_raises_the_top_and_keeps_the_baseline():
    plain = typeset("x", 10.0, *FONTS)
    tall = typeset("x $display(sum_(n=1)^N)$", 10.0, *FONTS)
    assert tall.top > plain.top
    for shape in (plain, tall):  # the x sits on the baseline, which is the frame's origin
        x = shape.nodes[0]
        assert isinstance(x, Use)
        assert x.bounds().y0 == pytest.approx(0)


def test_unknown_font_family_raises_naming_it():
    with pytest.raises(ValueError, match="no such sans"):  # typst writes the name in lowercase
        typeset("x", 10.0, "No Such Sans", *FONTS[1:])


def test_block_equation_keeps_the_plain_box():
    # regression: `$ x $` is a block equation in typst, which once fell to a line below the baseline marker
    plain, block = typeset("x", 10.0, *FONTS), typeset("$ x $", 10.0, *FONTS)
    assert (block.top, block.bottom) == pytest.approx((plain.top, plain.bottom))


def test_emoji_raises_rather_than_crashing():
    # regression: typst draws an emoji as an image, which once raised an AttributeError
    with pytest.raises(ValueError, match="emoji"):
        typeset("😀", 10.0, *FONTS)
