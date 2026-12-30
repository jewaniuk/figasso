"""Typesetting typst markup with one shared compiler, into glyphs and the metrics a text box needs."""

import functools
import pathlib
import warnings
from dataclasses import dataclass

import typst

from figasso.geometry import Affine
from figasso.svg import Node
from figasso.text.glyphs import FILL, MARKER_FILL, read_svg

_HERE = pathlib.Path(__file__).parent
MACROS = (_HERE / "macros.typ").read_text()  # figasso's own macros, available to every label
FONTS = _HERE.parent / "fonts" / "newcm"  # bundled new computer modern, sans and serif

COMPILER = typst.Compiler(font_paths=[str(FONTS)])  # reused, since a fresh compiler costs about 180 ms per call
_UNKNOWN_FONT = "unknown font family: "  # start of typst's warning for a family it cannot find


@dataclass(frozen=True, slots=True)
class Typeset:
    """Typeset markup, in a y-up pt frame whose origin is on the first baseline at the left edge of the box.

    The box runs from the font's ascender to its descender, so every plain string at one size has the same box unless
    math makes it taller.

    Attributes:
        nodes: glyphs placed with `Use`, and rules as `Path`s, in paint order
        width: width of the box in pt
        top: height of the box's top above the baseline in pt
        bottom: height of the box's bottom above the baseline in pt, negative since it lies below
        cap: height of the font's capitals above the baseline in pt, where the tops of capitals and digits sit
    """

    nodes: tuple[Node, ...]
    width: float
    top: float
    bottom: float
    cap: float


@functools.cache
def typeset(markup: str, size: float, font: str, math_font: str, preamble: str) -> Typeset:
    """Typeset typst markup, measuring its baseline from a zero-width marker glyph set before it.

    Args:
        markup: typst markup, such as `"number of photons"` or `"$10^(-2)$"`
        size: font size in pt
        font: font family of text outside math
        math_font: font family of math
        preamble: the user's own typst, placed after the font rules and macros

    Returns:
        glyphs and metrics

    Raises:
        ValueError: if a font family is neither bundled nor installed, or a glyph is an image, such as an emoji
    """
    # the markup is boxed so a block equation such as `$ x $` stays on the marker's line, and the box sits on the
    # baseline of its first line
    marked = f'#box(width: 0pt, text(fill: rgb("{MARKER_FILL}"))[x]);#box[{markup}]'
    source = _source(marked, size, font, math_font, preamble, top_edge="ascender", bottom_edge="descender")
    glyphs = read_svg(_compile(source))
    assert glyphs.marker is not None  # the marker is always set
    to_baseline = Affine.translate(0, -glyphs.marker)
    return Typeset(
        nodes=tuple(node.transformed(to_baseline) for node in glyphs.nodes),
        width=glyphs.width,
        top=-glyphs.marker,
        bottom=-glyphs.height - glyphs.marker,
        cap=_cap_height(size, font, math_font, preamble),
    )


@functools.cache
def _cap_height(size: float, font: str, math_font: str, preamble: str) -> float:
    """Measure the font's cap height, from a box that runs from cap height to baseline.

    Args:
        size: font size in pt
        font: font family of text outside math
        math_font: font family of math
        preamble: the user's own typst, which may change the font

    Returns:
        height of the capitals above the baseline in pt
    """
    source = _source("x", size, font, math_font, preamble, top_edge="cap-height", bottom_edge="baseline")
    return read_svg(_compile(source)).height


def _source(
    markup: str, size: float, font: str, math_font: str, preamble: str, *, top_edge: str, bottom_edge: str
) -> str:
    """Build a typst document holding only the markup, on a page that fits it, with no background.

    Args:
        markup: typst markup
        size: font size in pt
        font: font family of text outside math
        math_font: font family of math
        preamble: the user's own typst, placed after the font rules and macros
        top_edge: typst metric the text box starts at, such as `"ascender"`
        bottom_edge: typst metric the text box ends at, such as `"descender"`

    Returns:
        typst source
    """
    return (
        "#set page(width: auto, height: auto, margin: 0pt, fill: none)\n"
        f'#set text(font: "{font}", size: {size}pt, top-edge: "{top_edge}", bottom-edge: "{bottom_edge}", '
        f'fill: rgb("{FILL}"))\n'
        f'#show math.equation: set text(font: "{math_font}")\n'
        f"{MACROS}\n"
        f"{preamble}\n"
        f"{markup}"
    )


def _compile(source: str) -> str:
    """Compile a one-page typst document to svg.

    Args:
        source: typst source

    Returns:
        svg of the page

    Raises:
        ValueError: if a font family is neither bundled nor installed
    """
    output, diagnostics = COMPILER.compile_with_warnings(input=source.encode(), format="svg")
    for warning in diagnostics:  # named so as not to hide the `warnings` module
        if warning.message.startswith(_UNKNOWN_FONT):  # typst falls back silently otherwise
            family = warning.message.removeprefix(_UNKNOWN_FONT)
            raise ValueError(f"font family {family!r} is neither bundled with figasso nor installed")
        warnings.warn(f"typst: {warning.message}", stacklevel=2)
    assert isinstance(output, bytes)  # one page in, so one svg out
    return output.decode()
