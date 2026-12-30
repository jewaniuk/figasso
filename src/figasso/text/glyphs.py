"""Reading typst's svg into figasso nodes: glyphs placed with `Use`, and rules as `Path`s."""

import re
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from dataclasses import dataclass, replace

import numpy as np

from figasso.geometry import Affine
from figasso.svg import Command, Node, Path, Symbol, Use

FILL = "#010203"  # fill of the text, stripped from the output so glyphs inherit their group's fill
MARKER_FILL = "#030201"  # fill of the baseline marker glyph, measured and then dropped
_SVG = "{http://www.w3.org/2000/svg}"  # namespace of every element typst writes
_HREF = "{http://www.w3.org/1999/xlink}href"
_PATH_TOKEN = re.compile(r"-?[\d.]+(?:e-?\d+)?|[A-Za-z]")  # a number, exponent included, or a command letter
_TRANSFORM = re.compile(r"(matrix|translate)\(([^)]*)\)")
_ALPHA_HEX = re.compile(r"#[0-9a-f]{8}")  # a color with alpha, which typst writes as `#rrggbbaa`
_PLACEMENT = {"d", "transform", "x", "y", _HREF}  # attributes that place or shape an element, rather than paint it
_PAINT_DEFAULTS = {("fill", "currentColor"), ("fill-rule", "nonzero")}  # what a glyph's `Use` already gets


@dataclass(frozen=True, slots=True)
class Glyphs:
    """A typst page read into nodes, in a y-up pt frame whose origin is the page's top-left corner.

    Attributes:
        nodes: glyphs placed with `Use`, and rules as `Path`s, in paint order
        width: page width in pt
        height: page height in pt
        marker: y of the baseline marker glyph's origin, or `None` if the page has none
    """

    nodes: tuple[Node, ...]
    width: float
    height: float
    marker: float | None


def read_svg(svg: str) -> Glyphs:
    """Read typst's svg of one page into nodes.

    Glyphs set in `FILL` inherit their fill, and strokes and fills in it become `currentColor`. Any other paint typst
    wrote, set in the markup itself, is kept.

    Args:
        svg: svg typst wrote for the page

    Returns:
        nodes and size of the page, with the baseline marker measured and left out

    Raises:
        ValueError: if typst drew a glyph as an image, such as an emoji, rather than as an outline
    """
    root = ET.fromstring(svg)
    _, _, width, height = (float(value) for value in root.attrib["viewBox"].split())
    outlines = {}  # glyph outlines by id
    for symbol in root.iter(f"{_SVG}symbol"):
        path = symbol.find(f"{_SVG}path")
        if path is None:
            raise ValueError("typst drew a glyph as an image, such as an emoji, which text cannot set as an outline")
        outlines[symbol.attrib["id"]] = read_path(path.attrib["d"])

    nodes: list[Node] = []
    marker = None
    for element, to_page in _drawn(root, Affine()):
        to_frame = Affine.scale(1, -1) @ to_page  # the y-down page to the y-up frame
        if element.tag == f"{_SVG}use":
            place = to_frame @ Affine.translate(float(element.get("x", 0)), float(element.get("y", 0)))
            # the marker is set before the markup, so a later glyph in its fill is the user's
            if element.get("fill") == MARKER_FILL and marker is None:
                marker = place.f
                continue
            outline = outlines[element.attrib[_HREF].removeprefix("#")]
            outline = replace(outline, attrs={"fill": "inherit"}).transformed(replace(place, e=0.0, f=0.0))
            attrs = {name: value for name, value in _paint(element).items() if (name, value) not in _PAINT_DEFAULTS}
            nodes.append(Use(symbol=Symbol(children=[outline]), at=(place.e, place.f), attrs=attrs))
        else:
            nodes.append(replace(read_path(element.attrib["d"]), attrs=_paint(element)).transformed(to_frame))
    return Glyphs(tuple(nodes), width, height, marker)


def _paint(element: ET.Element) -> dict[str, str]:
    """Copy the paint typst wrote on an element, as attributes for its node.

    The text's placeholder fill becomes `currentColor`, and a color with alpha is split into a color and an opacity,
    since not every renderer reads `#rrggbbaa`.

    Args:
        element: `use` or `path` typst wrote

    Returns:
        paint attributes, such as `fill`, `stroke` and `stroke-width`
    """
    paint = {}
    for name, value in element.attrib.items():
        if name in _PLACEMENT:
            continue
        if value == FILL:
            value = "currentColor"
        elif _ALPHA_HEX.fullmatch(value):
            paint[f"{name}-opacity"] = format(int(value[7:], 16) / 255, ".3g")
            value = value[:7]
        paint[name] = value
    return paint


def read_path(d: str) -> Path:
    """Read an svg path string in the subset typst writes.

    typst writes a leading `M`, then relative `m`, `l`, `h`, `v` and `c`, and `Z`, each with its own letter.

    Args:
        d: path string

    Returns:
        path drawing the same outline, without paint

    Raises:
        ValueError: if the string uses a command outside the expected subset
    """
    vertices: list[tuple[float, float]] = []
    commands: list[Command] = []
    pen = start = (0.0, 0.0)
    tokens = _PATH_TOKEN.findall(d)
    letters = [i for i, token in enumerate(tokens) if token.isalpha()]
    for i, j in zip(letters, [*letters[1:], len(tokens)], strict=True):
        letter, v = tokens[i], [float(token) for token in tokens[i + 1 : j]]
        x, y = pen
        match letter:
            case "M" | "m":
                if commands and commands[-1] == Command.MOVE:  # only the last of several moves starts a subpath
                    vertices.pop()
                    commands.pop()
                pen = start = (v[0], v[1]) if letter == "M" else (x + v[0], y + v[1])
                points, command = [pen], Command.MOVE
            case "l" | "h" | "v":
                dx, dy = (v[0], v[1]) if letter == "l" else (v[0], 0.0) if letter == "h" else (0.0, v[0])
                pen = (x + dx, y + dy)
                points, command = [pen], Command.LINE
            case "c":
                points = [(x + v[0], y + v[1]), (x + v[2], y + v[3]), (x + v[4], y + v[5])]
                pen, command = points[-1], Command.CUBIC
            case "Z":
                pen = start
                points, command = [start], Command.CLOSE
            case _:
                raise ValueError(f"typst wrote the path command {letter!r}, which text does not read")
        vertices.extend(points)
        commands.extend([command] * len(points))
    return Path(vertices=np.array(vertices).reshape(-1, 2), commands=np.array(commands, dtype=np.uint8))


def _drawn(element: ET.Element, to_page: Affine) -> Iterator[tuple[ET.Element, Affine]]:
    """Find every glyph and path drawn on the page, outside the defs.

    Args:
        element: element to search, itself included
        to_page: map from the element's parent's coordinates to the page

    Yields:
        each `use` and `path`, with the map from its own coordinates to the y-down page in pt
    """
    to_page = to_page @ _read_transform(element.get("transform", ""))
    if element.tag in (f"{_SVG}use", f"{_SVG}path"):
        yield element, to_page
    elif element.tag != f"{_SVG}defs":
        for child in element:
            yield from _drawn(child, to_page)


def _read_transform(text: str) -> Affine:
    """Read an svg `transform` in the subset typst writes, `matrix` and `translate`.

    Args:
        text: attribute value, empty for none

    Returns:
        transform it describes
    """
    affine = Affine()
    for name, args in _TRANSFORM.findall(text):
        values = [float(arg) for arg in args.split()]
        affine = affine @ (Affine(*values) if name == "matrix" else Affine.translate(*values))
    return affine
