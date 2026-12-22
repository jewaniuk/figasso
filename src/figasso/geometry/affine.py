"""Affine transforms of points and vectors, held as the six numbers of svg's `matrix(a b c d e f)`."""

import math
from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray

from figasso.geometry.points import as_points


@dataclass(frozen=True, slots=True)
class Affine:
    """An affine transform, held as the six numbers of svg's `matrix(a b c d e f)`.

    A point `(x, y)` maps to `(ax + cy + e, bx + dy + f)`. `Affine()` is the identity, and `outer @ inner` composes
    two transforms, applying `inner` first, as svg's `transform="outer inner"` does.

    Attributes:
        a: x scale, the x part of where the x axis maps
        b: the y part of where the x axis maps
        c: the x part of where the y axis maps
        d: y scale, the y part of where the y axis maps
        e: x translation
        f: y translation
    """

    a: float = 1.0
    b: float = 0.0
    c: float = 0.0
    d: float = 1.0
    e: float = 0.0
    f: float = 0.0

    @classmethod
    def translate(cls, dx: float, dy: float) -> Affine:
        """Make a transform that shifts by `(dx, dy)`.

        Args:
            dx: shift along x
            dy: shift along y

        Returns:
            translation transform
        """
        return cls(e=dx, f=dy)

    @classmethod
    def rotate(cls, angle: float) -> Affine:
        """Make a transform that rotates about the origin, counterclockwise in the y-up canvas.

        Args:
            angle: angle of rotation in radians, such as `30 * deg`

        Returns:
            rotation transform
        """
        cos, sin = math.cos(angle), math.sin(angle)
        return cls(a=cos, b=sin, c=-sin, d=cos)

    @classmethod
    def scale(cls, sx: float, sy: float | None = None) -> Affine:
        """Make a transform that scales about the origin, where a negative factor reflects.

        Args:
            sx: factor along x
            sy: factor along y, `sx` if not given

        Returns:
            scaling transform
        """
        return cls(a=sx, d=sx if sy is None else sy)

    @classmethod
    def skew(cls, x_angle: float = 0.0, y_angle: float = 0.0) -> Affine:
        """Make a transform that skews, as svg's `skewX` and `skewY` do.

        Args:
            x_angle: angle in radians the y axis leans toward x
            y_angle: angle in radians the x axis leans toward y

        Returns:
            skew transform
        """
        return cls(b=math.tan(y_angle), c=math.tan(x_angle))

    @classmethod
    def flip_y(cls, height: float) -> Affine:
        """Make a transform that turns y-up points into the y-down coordinates of a box `height` tall.

        The box's bottom edge maps to `y = 0` at the top and back, so it is its own inverse. Escape hatches use it to
        write plain svg from y-up data.

        Args:
            height: height of the box

        Returns:
            transform mapping `(x, y)` to `(x, height - y)`
        """
        return cls(d=-1.0, f=height)

    def __matmul__(self, inner: Affine) -> Affine:
        return Affine(
            a=self.a * inner.a + self.c * inner.b,
            b=self.b * inner.a + self.d * inner.b,
            c=self.a * inner.c + self.c * inner.d,
            d=self.b * inner.c + self.d * inner.d,
            e=self.a * inner.e + self.c * inner.f + self.e,
            f=self.b * inner.e + self.d * inner.f + self.f,
        )

    def inverse(self) -> Affine:
        """Find the transform that undoes this one.

        Returns:
            inverse transform

        Raises:
            ValueError: if the transform collapses the plane onto a line or point
        """
        det = self.a * self.d - self.b * self.c
        if det == 0:
            raise ValueError("cannot invert a transform that collapses the plane onto a line or point")
        return Affine(
            a=self.d / det,
            b=-self.b / det,
            c=-self.c / det,
            d=self.a / det,
            e=(self.c * self.f - self.d * self.e) / det,
            f=(self.b * self.e - self.a * self.f) / det,
        )

    def points(self, points: ArrayLike) -> NDArray[np.float64]:
        """Map points, translation included.

        Args:
            points: a point `(x, y)`, a `(2,)` array or an `(N, 2)` array

        Returns:
            mapped points as an `(N, 2)` array
        """
        return self.vectors(points) + (self.e, self.f)

    def vectors(self, vectors: ArrayLike) -> NDArray[np.float64]:
        """Map directions and offsets, which skip the translation.

        Args:
            vectors: a vector `(x, y)`, a `(2,)` array or an `(N, 2)` array

        Returns:
            mapped vectors as an `(N, 2)` array
        """
        return as_points(vectors) @ np.array([[self.a, self.b], [self.c, self.d]])
