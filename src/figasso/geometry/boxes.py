"""Axis-aligned boxes, used for layout's inner and outer boxes and for bounds."""

from dataclasses import dataclass
from typing import Literal

import numpy as np
from numpy.typing import ArrayLike, NDArray

from figasso.geometry.points import as_points

type Anchor = Literal[
    "top left", "top", "top right", "left", "center", "right", "bottom left", "bottom", "bottom right"
]


@dataclass(frozen=True, slots=True)
class Box:
    """An axis-aligned box in the y-up canvas, so its top is at `y1`.

    Attributes:
        x0: left edge
        y0: bottom edge
        x1: right edge
        y1: top edge
    """

    x0: float
    y0: float
    x1: float
    y1: float

    @classmethod
    def around(cls, points: ArrayLike) -> Box:
        """Find the smallest box holding every point.

        Args:
            points: a point `(x, y)`, a `(2,)` array or an `(N, 2)` array

        Returns:
            box around the points
        """
        array = as_points(points)
        (x0, y0), (x1, y1) = array.min(axis=0), array.max(axis=0)
        return cls(float(x0), float(y0), float(x1), float(y1))

    def union(self, other: Box) -> Box:
        """Find the smallest box holding both boxes.

        Args:
            other: box to hold along with this one

        Returns:
            box around both
        """
        return Box(min(self.x0, other.x0), min(self.y0, other.y0), max(self.x1, other.x1), max(self.y1, other.y1))

    def intersection(self, other: Box) -> Box | None:
        """Find the box both boxes share.

        Args:
            other: box to share with this one

        Returns:
            shared box, or `None` if the boxes do not overlap
        """
        x0, y0 = max(self.x0, other.x0), max(self.y0, other.y0)
        x1, y1 = min(self.x1, other.x1), min(self.y1, other.y1)
        return Box(x0, y0, x1, y1) if x0 <= x1 and y0 <= y1 else None

    def contains(self, other: Box) -> bool:
        """Check whether another box lies inside this one, edges included.

        Args:
            other: box to check

        Returns:
            whether `other` lies inside
        """
        return self.x0 <= other.x0 and self.y0 <= other.y0 and other.x1 <= self.x1 and other.y1 <= self.y1

    def anchor(self, name: Anchor) -> NDArray[np.float64]:
        """Find a named point on the box: a corner, the middle of an edge, or the center.

        Args:
            name: where the point is, such as `"top left"`, `"bottom"`, or `"center"`

        Returns:
            point as a `(2,)` array
        """
        words = name.split()
        x = self.x0 if "left" in words else self.x1 if "right" in words else (self.x0 + self.x1) / 2
        y = self.y1 if "top" in words else self.y0 if "bottom" in words else (self.y0 + self.y1) / 2
        return np.array([x, y])
