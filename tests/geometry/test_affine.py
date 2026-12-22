"""Composing, inverting and applying affine transforms."""

import numpy as np
import pytest

from figasso.geometry import Affine, deg


def test_composition_applies_inner_first():
    shift, double = Affine.translate(1, 0), Affine.scale(2)
    np.testing.assert_allclose((shift @ double).points((1, 0)), [[3, 0]])
    np.testing.assert_allclose((double @ shift).points((1, 0)), [[4, 0]])


def test_vectors_ignore_translation():
    np.testing.assert_allclose(Affine.translate(5, 5).vectors((1, 2)), [[1, 2]])


def test_inverse_round_trip():
    transform = Affine.translate(3, -1) @ Affine.rotate(30 * deg) @ Affine.scale(2, 0.5) @ Affine.skew(10 * deg)
    points = np.array([[0, 0], [1, 2], [-3, 4]])
    np.testing.assert_allclose(transform.inverse().points(transform.points(points)), points, atol=1e-12)


def test_rotation_is_counterclockwise():
    np.testing.assert_allclose(Affine.rotate(90 * deg).points((1, 0)), [[0, 1]], atol=1e-12)


def test_canvas_to_page_flips_y():
    # a panel 2 pt per canvas unit, whose box on the y-down page has its left edge at 10 pt and bottom at 120 pt
    to_page = Affine.translate(10, 120) @ Affine.scale(2, -2)
    np.testing.assert_allclose(to_page.points([[0, 0], [5, 10]]), [[10, 120], [20, 100]])


def test_singular_inverse_raises():
    with pytest.raises(ValueError):
        _ = Affine.scale(np.float64(0)).inverse()


def test_flip_y_swaps_bottom_and_top():
    flip = Affine.flip_y(3)
    np.testing.assert_allclose(flip.points([[1, 0], [1, 3], [2, 1]]), [[1, 3], [1, 0], [2, 2]])
