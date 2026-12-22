"""Paths drawn with a pen that knows its point and heading, held as vertex and command arrays."""

import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from enum import IntEnum
from typing import Self, override

import numpy as np
from numpy.typing import ArrayLike, NDArray

from figasso.geometry import Box, as_points
from figasso.svg.curves import (
    arc_cubics,
    cubic_at,
    cubic_extrema,
    cubic_lengths,
    cubic_param,
    cubic_velocity,
    line_cubics,
)
from figasso.svg.emit import Emit
from figasso.svg.paint import Paint
from figasso.svg.shapes import Shape


class Command(IntEnum):
    """What each vertex of a path does, as stored in its command array."""

    MOVE = 0  # starts a subpath
    LINE = 1  # ends a straight segment
    CUBIC = 2  # one of a cubic's three points, two control points, then its end
    CLOSE = 3  # closes the subpath back to its start, a copy of which it holds


_LETTERS = np.array(["M", "L", "C", "Z"])  # svg letter of each command, indexed by its value
_SEGMENT_VERTICES = {Command.LINE: 1, Command.CUBIC: 3, Command.CLOSE: 1}  # vertices one segment of each command adds


@dataclass(slots=True, kw_only=True)
class Path(Shape):
    """A path of straight segments and cubics, drawn with a builder whose calls chain and mix freely.

    Every call adds to the path and returns it. `_to` calls take absolute points and `_by` calls take points relative
    to the pen, while `forward`, `turn`, and `arc` follow the pen's heading:

    ```python
    p = Path(stroke=Stroke(paint=Colors.fg, width=0.6 * pt)).move_to(0, 0).line_to(2, 0).arc(0.5, 90 * deg)
    ```

    Attributes:
        vertices: `(N, 2)` points in canvas units, including control points
        commands: `(N,)` command of each vertex, a `Command` value
        fill: paint of the inside, none by default since most paths are open lines
    """

    vertices: NDArray[np.float64] = field(default_factory=lambda: np.zeros((0, 2)))
    commands: NDArray[np.uint8] = field(default_factory=lambda: np.zeros(0, dtype=np.uint8))
    fill: Paint = None
    _heading: float = field(default=0.0, init=False, repr=False, compare=False)  # pen direction in radians

    def __post_init__(self) -> None:
        self.vertices = as_points(self.vertices)
        self.commands = np.asarray(self.commands, dtype=np.uint8)
        if len(self.vertices) != len(self.commands):
            raise ValueError(f"expected a command per vertex, got {len(self.commands)} for {len(self.vertices)}")
        if len(self.vertices) > 1 and self.commands[-1] != Command.MOVE:
            self._heading = self._end_heading(Command(self.commands[-1]))

    def move_to(self, x: float, y: float) -> Self:
        """Start a new subpath at a point, keeping the heading.

        Args:
            x: x of the start
            y: y of the start

        Returns:
            this path
        """
        return self._add((x, y), Command.MOVE)

    def move_by(self, dx: float, dy: float) -> Self:
        """Start a new subpath at an offset from the pen, keeping the heading.

        Args:
            dx: offset along x
            dy: offset along y

        Returns:
            this path
        """
        x, y = self._pen() + (dx, dy)
        return self.move_to(x, y)

    def line_to(self, x: float, y: float) -> Self:
        """Draw a straight segment to a point.

        Args:
            x: x of the end
            y: y of the end

        Returns:
            this path
        """
        return self._add((x, y), Command.LINE)

    def line_by(self, dx: float, dy: float) -> Self:
        """Draw a straight segment by an offset from the pen.

        Args:
            dx: offset along x
            dy: offset along y

        Returns:
            this path
        """
        x, y = self._pen() + (dx, dy)
        return self.line_to(x, y)

    def cubic_to(self, control1: ArrayLike, control2: ArrayLike, end: ArrayLike) -> Self:
        """Draw a cubic Bézier to a point.

        Args:
            control1: control point leaving the pen
            control2: control point arriving at the end
            end: end point

        Returns:
            this path
        """
        return self._add(np.array([control1, control2, end], dtype=np.float64), Command.CUBIC)

    def cubic_by(self, control1: ArrayLike, control2: ArrayLike, end: ArrayLike) -> Self:
        """Draw a cubic Bézier with every point given relative to the pen.

        Args:
            control1: control point leaving the pen
            control2: control point arriving at the end
            end: end point

        Returns:
            this path
        """
        pen, points = self._pen(), np.asarray([control1, control2, end], dtype=np.float64)
        return self.cubic_to(*(pen + points))

    def quad_to(self, control: ArrayLike, end: ArrayLike) -> Self:
        """Draw a quadratic Bézier to a point, stored as the cubic that draws the same curve.

        Args:
            control: control point
            end: end point

        Returns:
            this path
        """
        pen, control, end = self._pen(), np.asarray(control, dtype=np.float64), np.asarray(end, dtype=np.float64)
        return self.cubic_to(pen + 2 / 3 * (control - pen), end + 2 / 3 * (control - end), end)

    def quad_by(self, control: ArrayLike, end: ArrayLike) -> Self:
        """Draw a quadratic Bézier with every point given relative to the pen.

        Args:
            control: control point
            end: end point

        Returns:
            this path
        """
        pen, points = self._pen(), np.asarray([control, end], dtype=np.float64)
        return self.quad_to(*(pen + points))

    def forward(self, distance: float) -> Self:
        """Draw a straight segment along the heading.

        Args:
            distance: length of the segment in canvas units

        Returns:
            this path
        """
        return self.line_by(distance * math.cos(self._heading), distance * math.sin(self._heading))

    def turn(self, angle: float) -> Self:
        """Turn the heading without drawing.

        Args:
            angle: angle in radians, counterclockwise if positive

        Returns:
            this path
        """
        self._heading += angle
        return self

    def arc(self, radius: float, angle: float) -> Self:
        """Draw a circular arc tangent to the heading, turning left for a positive angle and right for a negative.

        Args:
            radius: radius in canvas units
            angle: angle the heading turns through, in radians

        Returns:
            this path
        """
        if angle == 0:
            return self
        side = math.copysign(1, angle)  # the center lies to the left for a left turn
        heading = self._heading
        center = self._pen() + side * radius * np.array([-math.sin(heading), math.cos(heading)])
        self._add(arc_cubics(center, radius, heading - side * math.pi / 2, angle), Command.CUBIC)
        self._heading = heading + angle  # exact, rather than read back from the last cubic
        return self

    def close(self) -> Self:
        """Draw a straight segment back to the start of the subpath, and close it.

        Returns:
            this path
        """
        start = self.vertices[np.flatnonzero(self.commands == Command.MOVE)[-1]]
        return self._add(start, Command.CLOSE)

    def polyline(self, points: ArrayLike, radius: float = 0.0) -> Self:
        """Add a subpath through every point, with each corner rounded if a radius is given.

        Each corner's arc is tangent to both of its sides, and shrinks if needed to use at most half of either.

        Args:
            points: `(N, 2)` points in order
            radius: radius of the corners in canvas units

        Returns:
            this path
        """
        points = as_points(points)
        if radius == 0:
            return self._add(points[:1], Command.MOVE)._add(points[1:], Command.LINE)
        self.move_to(*points[0])
        for a, b, c in zip(points, points[1:], points[2:], strict=False):
            self._round_corner(a, b, c, radius)
        return self.line_to(*points[-1])

    def polygon(self, points: ArrayLike, radius: float = 0.0) -> Self:
        """Add a closed subpath through every point, with each corner rounded if a radius is given.

        Args:
            points: `(N, 2)` corners in order
            radius: radius of the corners in canvas units

        Returns:
            this path
        """
        points = as_points(points)
        if radius == 0:
            return self.polyline(points).close()
        self.move_to(*(points[-1] + points[0]) / 2)  # mid-side, so the first corner is rounded too
        for a, b, c in zip(np.roll(points, 1, axis=0), points, np.roll(points, -1, axis=0), strict=True):
            self._round_corner(a, b, c, radius)
        return self.close()

    @override
    def bounds(self) -> Box | None:
        if not len(self.vertices):
            return None
        vertices = self.transform.points(self.vertices)
        cubics = np.flatnonzero(self.commands == Command.CUBIC)[::3]  # first control point of each cubic
        on_curve = np.ones(len(vertices), dtype=bool)
        on_curve[cubics] = on_curve[cubics + 1] = False
        segments = vertices[cubics[:, None] + np.arange(-1, 3)]
        return Box.around(np.concatenate([vertices[on_curve], cubic_extrema(segments)]))

    def length(self) -> float:
        """Measure the path along its curve, where moves add nothing.

        Returns:
            length in canvas units
        """
        return float(cubic_lengths(self._segments()).sum())

    def point_at(self, fraction: float) -> tuple[NDArray[np.float64], float]:
        """Find the point a fraction of the way along the path, and the direction of the path there.

        Args:
            fraction: from 0 at the start to 1 at the end, so `distance / path.length()` for a distance

        Returns:
            point as a `(2,)` array, and the angle of the tangent in radians

        Raises:
            ValueError: if the fraction is outside 0 to 1, or the path draws nothing
        """
        if not 0 <= fraction <= 1:
            raise ValueError(f"expected a fraction from 0 to 1, got {fraction}")
        segments = self._segments()
        lengths = cubic_lengths(segments)
        segments, lengths = segments[lengths > 0], lengths[lengths > 0]  # pieces of zero length have no direction
        if len(lengths) == 0:
            raise ValueError("cannot find a point along a path that draws nothing")
        ends = np.cumsum(lengths)
        target = fraction * ends[-1]
        i = min(int(np.searchsorted(ends, target)), len(lengths) - 1)
        segment, length = segments[i], float(lengths[i])
        t = cubic_param(segment, min(max(target - (ends[i] - length), 0.0), length), length)
        dx, dy = cubic_velocity(segment[None], np.array([t]))[0, 0]
        if math.hypot(dx, dy) <= 1e-12 * length:  # a control point on an end, so look just inside
            dx, dy = cubic_velocity(segment[None], np.array([min(max(t, 1e-6), 1 - 1e-6)]))[0, 0]
        return cubic_at(segment[None], np.array([t]))[0], math.atan2(dy, dx)

    @override
    def _emit(self, ctx: Emit) -> ET.Element:
        text = ctx.numbers((ctx.to_page @ self.transform).points(self.vertices))
        words = np.char.add(np.char.add(text[:, 0], " "), text[:, 1])
        codes = self.commands

        # svg repeats a command for more points without its letter, except after a move, where they become lines
        lettered = np.r_[True, codes[1:] != codes[:-1]] | (codes == Command.MOVE)
        words = np.where(lettered, np.char.add(_LETTERS[codes], words), words)
        words = np.where(codes == Command.CLOSE, "Z", words)
        return ctx.element("path", {"d": " ".join(words.tolist())} | self._paint(ctx))

    def _pen(self) -> NDArray[np.float64]:
        """Find where the pen is.

        Returns:
            pen point as a `(2,)` array
        """
        return self.vertices[-1]

    def _add(self, points: ArrayLike, command: Command) -> Self:
        """Append points that share a command, and turn the heading to the end of what they draw.

        Args:
            points: a point `(x, y)` or an `(N, 2)` array
            command: command of every point

        Returns:
            this path

        Raises:
            ValueError: if the path would start with anything but a move
        """
        points = as_points(points)
        if len(points) == 0:
            return self
        if len(self.vertices) == 0 and command != Command.MOVE:
            raise ValueError("start a path with `move_to`")
        self.vertices = np.concatenate([self.vertices, points])
        self.commands = np.concatenate([self.commands, np.full(len(points), command, dtype=np.uint8)])
        if command != Command.MOVE:
            self._heading = self._end_heading(command)
        return self

    def _end_heading(self, command: Command) -> float:
        """Find the direction the last segment ends in, from the nearest earlier point that differs from its end.

        Args:
            command: command of the last segment, which sets how many points before its end belong to it

        Returns:
            heading in radians, unchanged if the segment has no length
        """
        end = self.vertices[-1]
        for before in self.vertices[-2 : -2 - _SEGMENT_VERTICES[command] : -1]:
            if not np.array_equal(before, end):
                dx, dy = end - before
                return math.atan2(dy, dx)
        return self._heading

    def _round_corner(
        self, a: NDArray[np.float64], b: NDArray[np.float64], c: NDArray[np.float64], radius: float
    ) -> None:
        """Draw toward a corner `b` between sides `ab` and `bc`, and round it with an arc tangent to both.

        Args:
            a: point before the corner
            b: corner
            c: point after the corner
            radius: radius of the arc in canvas units, shrunk to use at most half of either side
        """
        ab, bc = b - a, c - b
        lab, lbc = math.hypot(*ab), math.hypot(*bc)
        turn = math.atan2(ab[0] * bc[1] - ab[1] * bc[0], ab @ bc) if lab and lbc else 0.0
        if abs(turn) < 1e-12 or abs(turn) > math.pi - 1e-12:  # straight on or straight back, so nothing to round
            self.line_to(*b)
            return
        half = math.tan(abs(turn) / 2)  # each tangent point lies radius * half from the corner
        reach = min(radius * half, lab / 2, lbc / 2)
        self.line_to(*(b - reach * ab / lab))
        self._heading = math.atan2(ab[1], ab[0])
        self.arc(reach / half, turn)

    def _segments(self) -> NDArray[np.float64]:
        """List every drawn piece in order as a cubic, with straight segments and closes written as cubics.

        Returns:
            `(S, 4, 2)` cubics in canvas units, after the transform
        """
        vertices = self.transform.points(self.vertices)
        lines = np.flatnonzero((self.commands == Command.LINE) | (self.commands == Command.CLOSE))
        cubics = np.flatnonzero(self.commands == Command.CUBIC)[::3]
        pieces = np.concatenate(
            [line_cubics(vertices[lines - 1], vertices[lines]), vertices[cubics[:, None] + np.arange(-1, 3)]]
        )
        return pieces[np.argsort(np.concatenate([lines, cubics]), kind="stable")]
