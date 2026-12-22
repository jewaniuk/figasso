"""Path building, exact bounds, lengths, and points along a path, and the path data they are written as."""

import math

import numpy as np
import pytest

from figasso.geometry import Affine, Box, Units, deg
from figasso.svg import Emit, Path
from figasso.svg.curves import arc_cubics, cubic_at


def test_arc_cubics_stay_on_the_circle():
    points = arc_cubics((0, 0), 1, 0, 270 * deg)  # three cubics, a quarter turn each
    starts = np.concatenate([[(1.0, 0.0)], points[2::3][:-1]])
    cubics = np.concatenate([starts[:, None], points.reshape(-1, 3, 2)], axis=1)
    t = np.linspace(0, 1, 101)
    samples = np.concatenate([cubic_at(np.repeat(cubic[None], len(t), axis=0), t) for cubic in cubics])
    assert len(cubics) == 3
    assert np.abs(np.hypot(*samples.T) - 1).max() < 3e-4


def test_bounds_reach_cubic_extrema_not_control_points():
    box = Path().move_to(0, 0).cubic_to((0, 1), (1, 1), (1, 0)).bounds()
    assert box is not None
    assert (box.x0, box.y0, box.x1, box.y1) == pytest.approx((0, 0, 1, 0.75))


def test_bounds_of_a_path_without_cubics():
    assert Path().move_to(0, 0).line_to(2, 1).bounds() == Box(0, 0, 2, 1)  # regression: no cubics crashed


def test_empty_path_draws_nothing():
    assert Path().bounds() is None


def test_circle_path_length_is_its_circumference():
    circle = Path().move_to(2, 0).turn(90 * deg).arc(2, 360 * deg)
    assert circle.length() == pytest.approx(2 * math.pi * 2, rel=1e-3)


def test_point_at_on_a_straight_segment():
    point, angle = Path().move_to(0, 0).line_to(2, 2).point_at(0.5)
    np.testing.assert_allclose(point, [1, 1])
    assert angle == pytest.approx(45 * deg)


def test_to_and_by_reach_the_same_points():
    absolute = Path().move_to(1, 1).line_to(3, 2).cubic_to((4, 2), (5, 3), (5, 4)).quad_to((5, 5), (4, 6))
    relative = Path().move_to(1, 1).line_by(2, 1).cubic_by((1, 0), (2, 1), (2, 2)).quad_by((0, 1), (-1, 2))
    np.testing.assert_allclose(absolute.vertices, relative.vertices)
    np.testing.assert_allclose(Path().move_to(1, 1).move_by(2, 3).vertices[-1], [3, 4])


def test_heading_calls_follow_the_pen():
    path = Path().move_to(0, 0).forward(1).arc(1, 90 * deg).forward(1)
    np.testing.assert_allclose(path.vertices[-1], [2, 2], atol=1e-12)


def test_path_data_drops_repeated_letters():
    ctx = Emit(to_page=Affine(), units=Units(canvas=1, em=10), prefix="fig")
    path = Path().move_to(0, 0).line_to(1, 0).line_to(1, 1).close().move_to(2, 2).line_to(3, 3)
    assert path.emit(ctx).attrib["d"] == "M0 0 L1 0 1 1 Z M2 2 L3 3"


def test_rounded_polygon_keeps_within_its_corners():
    square = Path().polygon([(0, 0), (1, 0), (1, 1), (0, 1)], radius=0.25)
    box = square.bounds()
    assert box is not None
    assert (box.x0, box.y0, box.x1, box.y1) == pytest.approx((0, 0, 1, 1))
    assert square.length() == pytest.approx(4 - 8 * 0.25 + 2 * math.pi * 0.25, rel=1e-3)
