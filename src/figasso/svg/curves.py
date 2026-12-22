"""Cubic Bézier math on arrays: circular arcs as cubics, extrema, lengths, and points along a curve.

A batch of cubics is an `(M, 4, 2)` array, holding the start, two control points, and end of each.
"""

import math

import numpy as np
from numpy.typing import ArrayLike, NDArray

MAX_ARC_SPAN = math.pi / 2  # widest arc one cubic draws, keeping it within 0.03% of the radius from the circle


# 24-point gauss-legendre quadrature, moved from [-1, 1] to [0, 1], which measures lengths far below visible error
_GAUSS_NODES, _GAUSS_WEIGHTS = np.polynomial.legendre.leggauss(24)
_GAUSS_T = (_GAUSS_NODES + 1) / 2
_GAUSS_W = _GAUSS_WEIGHTS / 2


def arc_cubics(center: ArrayLike, radius: float, start: float, span: float) -> NDArray[np.float64]:
    """Draw a circular arc as cubics of at most `MAX_ARC_SPAN` each.

    Args:
        center: center of the circle
        radius: radius of the circle
        start: angle of the arc's start on the circle, in radians
        span: angle the arc turns through, counterclockwise if positive

    Returns:
        `(3n, 2)` control points and end of each cubic in turn, without the arc's start
    """
    n = max(1, math.ceil(abs(span) / MAX_ARC_SPAN - 1e-9))  # the small margin keeps a quarter turn in one cubic
    angles = start + span * np.arange(n + 1) / n
    k = 4 / 3 * math.tan(span / n / 4)  # control arm length on the unit circle
    a, b = angles[:-1], angles[1:]
    c1 = np.stack([np.cos(a) - k * np.sin(a), np.sin(a) + k * np.cos(a)], axis=-1)
    c2 = np.stack([np.cos(b) + k * np.sin(b), np.sin(b) - k * np.cos(b)], axis=-1)
    end = np.stack([np.cos(b), np.sin(b)], axis=-1)
    return np.asarray(center, dtype=np.float64) + radius * np.stack([c1, c2, end], axis=1).reshape(-1, 2)


def line_cubics(starts: NDArray[np.float64], ends: NDArray[np.float64]) -> NDArray[np.float64]:
    """Write straight segments as cubics with control points at thirds, so they are drawn at constant speed.

    Args:
        starts: `(M, 2)` start of each segment
        ends: `(M, 2)` end of each segment

    Returns:
        `(M, 4, 2)` cubics
    """
    third = (ends - starts) / 3
    return np.stack([starts, starts + third, ends - third, ends], axis=1)


def cubic_at(cubics: NDArray[np.float64], t: NDArray[np.float64]) -> NDArray[np.float64]:
    """Find a point on each cubic.

    Args:
        cubics: `(M, 4, 2)` cubics
        t: `(M,)` parameter on each cubic, from 0 at its start to 1 at its end

    Returns:
        `(M, 2)` points
    """
    t = t[:, None]
    s = 1 - t
    return s**3 * cubics[:, 0] + 3 * s * s * t * cubics[:, 1] + 3 * s * t * t * cubics[:, 2] + t**3 * cubics[:, 3]


def cubic_velocity(cubics: NDArray[np.float64], t: NDArray[np.float64]) -> NDArray[np.float64]:
    """Find the derivative of every cubic at every parameter.

    Args:
        cubics: `(M, 4, 2)` cubics
        t: `(K,)` parameters, shared by every cubic

    Returns:
        `(M, K, 2)` derivatives
    """
    p0, p1, p2, p3 = (cubics[:, i, None, :] for i in range(4))
    t = t[:, None]
    s = 1 - t
    return 3 * (s * s * (p1 - p0) + 2 * s * t * (p2 - p1) + t * t * (p3 - p2))


def cubic_lengths(cubics: NDArray[np.float64], upto: float = 1.0) -> NDArray[np.float64]:
    """Measure each cubic along its curve, from its start to a parameter.

    Args:
        cubics: `(M, 4, 2)` cubics
        upto: parameter to measure to, shared by every cubic

    Returns:
        `(M,)` lengths
    """
    speed = np.linalg.norm(cubic_velocity(cubics, upto * _GAUSS_T), axis=-1)
    return upto * speed @ _GAUSS_W


def cubic_extrema(cubics: NDArray[np.float64]) -> NDArray[np.float64]:
    """Find the points inside each cubic where x or y turns around, which with the ends give its exact bounds.

    Args:
        cubics: `(M, 4, 2)` cubics

    Returns:
        `(K, 2)` turning points, in no particular order
    """
    p0, p1, p2, p3 = (cubics[:, i] for i in range(4))

    # the derivative divided by 3 is at^2 + bt + c, for x and y at once
    a, b, c = -p0 + 3 * p1 - 3 * p2 + p3, 2 * (p0 - 2 * p1 + p2), p1 - p0
    quadratic = np.abs(a) > 1e-12
    with np.errstate(divide="ignore", invalid="ignore"):  # roots that do not exist become nan or inf, dropped below
        root = np.sqrt(b * b - 4 * a * c)
        roots = np.stack(
            [
                np.where(quadratic, (-b + root) / (2 * a), np.nan),
                np.where(quadratic, (-b - root) / (2 * a), np.nan),
                np.where(quadratic, np.nan, -c / b),  # the derivative is linear
            ],
            axis=-1,
        ).reshape(len(cubics), 6)  # three roots each for x and y, explicit so no cubics works too
    which, where = np.nonzero((roots > 0) & (roots < 1))
    return cubic_at(cubics[which], roots[which, where])


def cubic_param(cubic: NDArray[np.float64], distance: float, length: float) -> float:
    """Find the parameter at which a cubic has drawn a distance along its curve.

    Takes newton steps, and bisects whenever a step leaves the bracket around the answer.

    Args:
        cubic: `(4, 2)` cubic
        distance: distance along the curve from its start
        length: length of the whole cubic

    Returns:
        parameter, from 0 to 1
    """
    cubics = cubic[None]
    low, high, t = 0.0, 1.0, distance / length
    for _ in range(50):
        error = float(cubic_lengths(cubics, t)[0]) - distance
        if abs(error) <= 1e-12 * length:
            break
        low, high = (low, t) if error > 0 else (t, high)
        speed = float(np.linalg.norm(cubic_velocity(cubics, np.array([t]))[0, 0]))
        step = t - error / speed if speed > 0 else low
        t = step if low < step < high else (low + high) / 2
    return t
