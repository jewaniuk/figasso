"""Rectangles, circles, ellipses, lines, and images, each kept as its own svg element under any transform."""

import base64
import math
import mimetypes
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Self, override

from numpy.typing import ArrayLike

from figasso.geometry import Affine, Box, Length, as_points
from figasso.svg.emit import Emit
from figasso.svg.node import Node
from figasso.svg.paint import Paint, Stroke, paint_attrs
from figasso.theme import Colors

_ROTATED = {"vector-effect": "non-scaling-stroke"}  # keeps stroke widths in pt under an element's own transform


@dataclass(slots=True, kw_only=True)
class Shape(Node):
    """An element with an inside to fill and an outline, drawn through its own transform.

    Attributes:
        fill: paint of the inside
        stroke: outline, or `None` for none
        transform: transform the shape is drawn through, in canvas units, applied before the page map
    """

    fill: Paint = Colors.fg
    stroke: Stroke | None = None
    transform: Affine = field(default_factory=Affine)

    @override
    def transformed(self, affine: Affine) -> Self:
        """Copy the shape with `affine` applied after its own transform.

        Args:
            affine: transform in canvas units

        Returns:
            transformed copy
        """
        return replace(self, transform=affine @ self.transform)

    def _paint(self, ctx: Emit, frame: Affine | None = None) -> dict[str, str]:
        """Write the fill and outline as presentation attributes.

        Args:
            ctx: context the figure is written with
            frame: map from the shape's own coordinates to the page, if it writes its own transform

        Returns:
            fill and stroke attributes
        """
        attrs = paint_attrs("fill", self.fill, ctx, frame)
        return attrs if self.stroke is None else attrs | self.stroke.attrs(ctx, frame)


@dataclass(slots=True, kw_only=True)
class Rect(Shape):
    """A rectangle, with corners rounded by a fixed radius if given.

    Attributes:
        x: left edge, before the transform
        y: bottom edge, before the transform
        width: width in canvas units
        height: height in canvas units
        radius: radius of the rounded corners, or `None` for sharp ones
    """

    x: float
    y: float
    width: float
    height: float
    radius: Length | None = None

    @override
    def bounds(self) -> Box:
        x0, y0, x1, y1 = self.x, self.y, self.x + self.width, self.y + self.height
        return Box.around(self.transform.points([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]))

    @override
    def _emit(self, ctx: Emit) -> ET.Element:
        page = ctx.to_page @ self.transform
        attrs, frame = _place_box(ctx, page, (self.x, self.y), (self.width, self.height))
        if self.radius is not None:
            attrs["rx"] = ctx.number(ctx.pt(self.radius))
        return ctx.element("rect", attrs | self._paint(ctx, frame))


@dataclass(slots=True, kw_only=True)
class Ellipse(Shape):
    """An ellipse with axes along x and y, before the transform.

    Attributes:
        center: center point
        rx: radius along x in canvas units
        ry: radius along y in canvas units
    """

    center: ArrayLike
    rx: float
    ry: float

    @override
    def bounds(self) -> Box:
        return _ellipse_bounds(self.transform, self.center, self.rx, self.ry)

    @override
    def _emit(self, ctx: Emit) -> ET.Element:
        attrs, frame = _place_ellipse(ctx, ctx.to_page @ self.transform, self.center, self.rx, self.ry)
        return ctx.element("ellipse", attrs | self._paint(ctx, frame))


@dataclass(slots=True, kw_only=True)
class Circle(Shape):
    """A circle, written as an ellipse if its transform stretches it.

    Attributes:
        center: center point
        radius: radius in canvas units
    """

    center: ArrayLike
    radius: float

    @override
    def bounds(self) -> Box:
        return _ellipse_bounds(self.transform, self.center, self.radius, self.radius)

    @override
    def _emit(self, ctx: Emit) -> ET.Element:
        page = ctx.to_page @ self.transform
        scale = math.hypot(page.a, page.b)
        if math.isclose(page.a * page.c + page.b * page.d, 0, abs_tol=1e-12 * scale**2) and math.isclose(
            scale, math.hypot(page.c, page.d)
        ):  # the page map only rotates and scales evenly, so the circle stays a circle
            (cx, cy), r = page.points(self.center)[0], self.radius * scale
            attrs = dict(zip(("cx", "cy", "r"), ctx.numbers([cx, cy, r])))
            return ctx.element("circle", attrs | self._paint(ctx))
        attrs, frame = _place_ellipse(ctx, page, self.center, self.radius, self.radius)
        return ctx.element("ellipse", attrs | self._paint(ctx, frame))


@dataclass(slots=True, kw_only=True)
class Line(Node):
    """A straight line between two points.

    Attributes:
        start: first point
        end: second point
        stroke: outline drawn along the line
    """

    start: ArrayLike
    end: ArrayLike
    stroke: Stroke

    @override
    def bounds(self) -> Box:
        return Box.around([as_points(self.start)[0], as_points(self.end)[0]])

    @override
    def transformed(self, affine: Affine) -> Self:
        return replace(self, start=affine.points(self.start)[0], end=affine.points(self.end)[0])

    @override
    def _emit(self, ctx: Emit) -> ET.Element:
        (x1, y1), (x2, y2) = ctx.to_page.points([as_points(self.start)[0], as_points(self.end)[0]])
        attrs = dict(zip(("x1", "y1", "x2", "y2"), ctx.numbers([x1, y1, x2, y2])))
        return ctx.element("line", attrs | self.stroke.attrs(ctx))


@dataclass(slots=True, kw_only=True)
class Image(Node):
    """A raster image stretched over a box, kept upright on the page unless its transform mirrors it.

    Attributes:
        source: image file, or with `embed` off, a path or url as the svg should link to it
        x: left edge, before the transform
        y: bottom edge, before the transform
        width: width in canvas units
        height: height in canvas units
        transform: transform the image is drawn through, in canvas units, applied before the page map
        embed: whether the file is copied into the svg, so the figure works on its own, or only linked
    """

    source: Path | str
    x: float
    y: float
    width: float
    height: float
    transform: Affine = field(default_factory=Affine)
    embed: bool = True

    @override
    def bounds(self) -> Box:
        x0, y0, x1, y1 = self.x, self.y, self.x + self.width, self.y + self.height
        return Box.around(self.transform.points([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]))

    @override
    def transformed(self, affine: Affine) -> Self:
        return replace(self, transform=affine @ self.transform)

    @override
    def _emit(self, ctx: Emit) -> ET.Element:
        # images run y-down, so place one from its top left corner with y flipped back
        top_down = Affine.translate(self.x, self.y + self.height) @ Affine.scale(1, -1)
        page = ctx.to_page @ self.transform @ top_down
        attrs, _ = _place_box(ctx, page, (0, 0), (self.width, self.height), upright=True)
        attrs |= {"href": _embed(self.source) if self.embed else str(self.source), "preserveAspectRatio": "none"}
        return ctx.element("image", attrs)


def _place_box(
    ctx: Emit, page: Affine, corner: tuple[float, float], size: tuple[float, float], *, upright: bool = False
) -> tuple[dict[str, str], Affine | None]:
    """Write a box's position and size on the page, with its own transform if the page map rotates or skews it.

    Args:
        ctx: context the figure is written with
        page: map from the box's coordinates to the page
        corner: bottom left corner
        size: width and height
        upright: whether a page map that mirrors the box must be written as a transform, as images need

    Returns:
        `x`, `y`, `width` and `height` attributes, and `transform` and `vector-effect` if needed, and the frame
            the box is written in, or `None` if it is written in page coordinates
    """
    names = ("x", "y", "width", "height")
    (x, y), (width, height) = corner, size
    if width < 0:  # svg draws nothing for a negative size, so the corner moves instead
        x, width = x + width, -width
    if height < 0:
        y, height = y + height, -height
    if page.b == 0 and page.c == 0 and not (upright and (page.a < 0 or page.d < 0)):
        corners = page.points([(x, y), (x + width, y + height)])
        low, size = corners.min(axis=0), abs(corners[1] - corners[0])
        return dict(zip(names, ctx.numbers([*low, *size]))), None
    frame, (sx, sy) = _split_scale(page)
    values = ctx.numbers([x * sx, y * sy, width * sx, height * sy])
    return dict(zip(names, values)) | {"transform": ctx.matrix(frame)} | _ROTATED, frame


def _place_ellipse(
    ctx: Emit, page: Affine, center: ArrayLike, rx: float, ry: float
) -> tuple[dict[str, str], Affine | None]:
    """Write an ellipse's center and radii on the page, with its own transform if the page map rotates or skews it.

    Args:
        ctx: context the figure is written with
        page: map from the ellipse's coordinates to the page
        center: center point
        rx: radius along x
        ry: radius along y

    Returns:
        `cx`, `cy`, `rx` and `ry` attributes, and `transform` and `vector-effect` if needed, and the frame the
            ellipse is written in, or `None` if it is written in page coordinates
    """
    names = ("cx", "cy", "rx", "ry")
    (cx, cy) = as_points(center)[0]
    if page.b == 0 and page.c == 0:
        (px, py) = page.points((cx, cy))[0]
        return dict(zip(names, ctx.numbers([px, py, rx * abs(page.a), ry * abs(page.d)]))), None
    frame, (sx, sy) = _split_scale(page)
    values = ctx.numbers([cx * sx, cy * sy, rx * sx, ry * sy])
    return dict(zip(names, values)) | {"transform": ctx.matrix(frame)} | _ROTATED, frame


def _split_scale(page: Affine) -> tuple[Affine, tuple[float, float]]:
    """Split a map into a scale along each axis and a frame that only rotates, skews, mirrors and shifts.

    Coordinates are scaled to pt before the frame is written, so they keep the context's precision.

    Args:
        page: map to split

    Returns:
        frame, and the scales along x and y, so that `page` is `frame @ Affine.scale(sx, sy)`
    """
    sx, sy = math.hypot(page.a, page.b), math.hypot(page.c, page.d)
    return Affine(page.a / sx, page.b / sx, page.c / sy, page.d / sy, page.e, page.f), (sx, sy)


def _ellipse_bounds(transform: Affine, center: ArrayLike, rx: float, ry: float) -> Box:
    """Find the exact box around an ellipse drawn through a transform.

    Args:
        transform: transform the ellipse is drawn through
        center: center point
        rx: radius along x
        ry: radius along y

    Returns:
        box around the transformed ellipse
    """
    (cx, cy) = transform.points(center)[0]
    half_x = math.hypot(transform.a * rx, transform.c * ry)
    half_y = math.hypot(transform.b * rx, transform.d * ry)
    return Box(cx - half_x, cy - half_y, cx + half_x, cy + half_y)


def _embed(source: Path | str) -> str:
    """Read an image file into a base64 data uri, so the svg carries the image itself.

    Args:
        source: image file

    Returns:
        `href` value holding the whole file
    """
    path = Path(source)
    mime = mimetypes.guess_type(path)[0] or "application/octet-stream"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"
