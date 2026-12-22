"""Fills and strokes, with colors written as values or as css variables, gradients, and tiled patterns."""

import math
import xml.etree.ElementTree as ET
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Literal

from numpy.typing import ArrayLike

from figasso.geometry import Affine, Length
from figasso.svg.emit import Emit
from figasso.svg.node import Node
from figasso.theme import Color, ColorValue, Mix
from figasso.theme.colors import rgba_to_hex

type ColorStop = tuple[float, Color | Mix | ColorValue]  # offset along a gradient from 0 to 1, and its color there


@dataclass(slots=True, kw_only=True)
class LinearGradient:
    """Colors blended along a line, as a paint, in canvas units so it lines up across elements.

    Attributes:
        start: point at offset 0
        end: point at offset 1
        stops: offsets and colors in order, any sequence of pairs, so one list can serve many gradients
    """

    start: ArrayLike
    end: ArrayLike
    stops: Sequence[ColorStop]

    def define(self, ctx: Emit, frame: Affine | None) -> str:
        """Add the gradient to the defs.

        Args:
            ctx: context the figure is written with
            frame: map from the painted element's own coordinates to the page, or `None` if it is drawn in page
                coordinates

        Returns:
            id of the gradient
        """
        (x1, y1), (x2, y2) = ctx.to_page.points(self.start)[0], ctx.to_page.points(self.end)[0]
        attrs = dict(zip(("x1", "y1", "x2", "y2"), ctx.numbers([x1, y1, x2, y2])))
        element = ET.Element("linearGradient", attrs | _paint_space("gradientTransform", frame, ctx))
        element.extend(_stops(self.stops, ctx))
        return ctx.define(element)


@dataclass(slots=True, kw_only=True)
class RadialGradient:
    """Colors blended outward from a center, as a paint, in canvas units so it lines up across elements.

    Attributes:
        center: point at offset 0
        radius: distance to offset 1 in canvas units
        stops: offsets and colors in order, any sequence of pairs, so one list can serve many gradients
    """

    center: ArrayLike
    radius: float
    stops: Sequence[ColorStop]

    def define(self, ctx: Emit, frame: Affine | None) -> str:
        """Add the gradient to the defs.

        Args:
            ctx: context the figure is written with
            frame: map from the painted element's own coordinates to the page, or `None` if it is drawn in page
                coordinates

        Returns:
            id of the gradient
        """
        (cx, cy) = ctx.to_page.points(self.center)[0]
        r = self.radius * math.hypot(ctx.to_page.a, ctx.to_page.b)  # canvas units are the same size along x and y
        attrs = dict(zip(("cx", "cy", "r"), ctx.numbers([cx, cy, r])))
        element = ET.Element("radialGradient", attrs | _paint_space("gradientTransform", frame, ctx))
        element.extend(_stops(self.stops, ctx))
        return ctx.define(element)


@dataclass(slots=True, kw_only=True)
class Pattern:
    """A tile of elements repeated across the plane, as a paint, such as hatching.

    Attributes:
        children: elements drawn in the tile, in canvas units with the tile's bottom left corner at the origin
        width: width of the tile in canvas units
        height: height of the tile in canvas units
    """

    children: list[Node] = field(default_factory=list)
    width: float
    height: float

    def define(self, ctx: Emit, frame: Affine | None) -> str:
        """Add the pattern to the defs.

        Args:
            ctx: context the figure is written with
            frame: map from the painted element's own coordinates to the page, or `None` if it is drawn in page
                coordinates

        Returns:
            id of the pattern
        """
        top_left = ctx.to_page.points((0, self.height))[0]
        size = abs(ctx.to_page.vectors((self.width, self.height))[0])
        attrs = dict(zip(("x", "y", "width", "height"), ctx.numbers([*top_left, *size])))
        element = ET.Element("pattern", attrs | _paint_space("patternTransform", frame, ctx))

        # a tile's content is drawn relative to its top left corner
        inner = ctx.with_page(Affine.translate(-top_left[0], -top_left[1]) @ ctx.to_page)
        element.extend(child.emit(inner) for child in self.children)
        return ctx.define(element)


type Paint = Color | Mix | ColorValue | LinearGradient | RadialGradient | Pattern | None  # `None` paints nothing
type StrokeCap = Literal["butt", "round", "square"]
type StrokeJoin = Literal["miter", "round", "bevel"]


@dataclass(slots=True, kw_only=True)
class Stroke:
    """An outline.

    Attributes:
        paint: color of the outline
        width: line width
        dash: alternating dash and gap lengths, or `None` for a solid line
        cap: shape of line ends
        join: shape of corners
    """

    paint: Paint
    width: Length
    dash: tuple[Length, ...] | None = None
    cap: StrokeCap = "butt"
    join: StrokeJoin = "miter"

    def attrs(self, ctx: Emit, frame: Affine | None = None) -> dict[str, str]:
        """Write the outline as presentation attributes.

        Args:
            ctx: context the figure is written with
            frame: map from the element's own coordinates to the page, if it writes its own transform

        Returns:
            stroke attributes, leaving out svg defaults
        """
        attrs = paint_attrs("stroke", self.paint, ctx, frame) | {"stroke-width": ctx.number(ctx.pt(self.width))}
        if self.dash is not None:
            attrs["stroke-dasharray"] = " ".join(ctx.numbers([ctx.pt(d) for d in self.dash]))
        if self.cap != "butt":
            attrs["stroke-linecap"] = self.cap
        if self.join != "miter":
            attrs["stroke-linejoin"] = self.join
        return attrs


def paint_attrs(prop: str, paint: Paint, ctx: Emit, frame: Affine | None = None) -> dict[str, str]:
    """Write a paint as presentation attributes.

    A gradient or pattern is added to the defs and referenced. A named color is a css variable with the figure's
    prefix if the context asks for them, and a mix of one becomes css `color-mix`. Anything else is resolved in the
    context's color set, with alpha written as its own opacity, since not every renderer reads `#rrggbbaa`.

    Args:
        prop: property painted, `"fill"`, `"stroke"` or `"stop-color"`
        paint: paint to write
        ctx: context the figure is written with
        frame: map from the element's own coordinates to the page, if it writes its own transform

    Returns:
        attributes setting the paint

    Raises:
        ValueError: if a named color is not in the theme's colors
    """
    if paint is None:
        return {prop: "none"}
    if isinstance(paint, LinearGradient | RadialGradient | Pattern):
        return {prop: f"url(#{paint.define(ctx, frame)})"}
    rgba = ctx.theme.colors.resolve(paint, ctx.color_set)  # also checks that every name is in the theme
    if ctx.css_vars:
        if isinstance(paint, Color) and paint.name is not None:
            return {prop: _css_color(paint, ctx)}
        if isinstance(paint, Mix) and any(isinstance(c, Color) and c.name is not None for c in (paint.a, paint.b)):
            a, b = _css_color(paint.a, ctx), _css_color(paint.b, ctx)
            return {prop: f"color-mix(in {paint.space}, {a}, {b} {ctx.number(paint.fraction * 100)}%)"}
    attrs = {prop: rgba_to_hex(rgba)[:7]}  # alpha goes in its own attribute
    if rgba[3] < 1:
        attrs[f"{prop.removesuffix('-color')}-opacity"] = ctx.number(rgba[3])  # `stop-color` takes `stop-opacity`
    return attrs


def _css_color(color: Color | ColorValue, ctx: Emit) -> str:
    """Write one side of a paint as css, a variable if it is named and hex otherwise.

    Args:
        color: color or color value
        ctx: context the figure is written with

    Returns:
        css color
    """
    if isinstance(color, Color) and color.name is not None:
        return f"var(--{ctx.id(color.name)})"
    return rgba_to_hex(ctx.theme.colors.resolve(color, ctx.color_set))


def _stops(stops: Sequence[ColorStop], ctx: Emit) -> list[ET.Element]:
    """Write a gradient's stops.

    Args:
        stops: offsets and colors in order
        ctx: context the figure is written with

    Returns:
        one `<stop>` per stop
    """
    return [
        ctx.element("stop", {"offset": ctx.number(offset)} | paint_attrs("stop-color", color, ctx))
        for offset, color in stops
    ]


def _paint_space(name: str, frame: Affine | None, ctx: Emit) -> dict[str, str]:
    """Write the transform that takes a paint from page coordinates into an element's own, if it has its own.

    Args:
        name: transform attribute, `"gradientTransform"` or `"patternTransform"`
        frame: map from the element's own coordinates to the page, or `None` if it is drawn in page coordinates
        ctx: context the figure is written with

    Returns:
        units set to the user space, and the transform if the element has its own
    """
    base = {"gradientTransform": "gradientUnits", "patternTransform": "patternUnits"}[name]
    attrs = {base: "userSpaceOnUse"}
    return attrs if frame is None else attrs | {name: ctx.matrix(frame.inverse())}
