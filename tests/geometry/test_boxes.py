"""Combining boxes, and finding their anchors."""

import numpy as np

from figasso.geometry import Box


def test_union_holds_both():
    assert Box(0, 0, 1, 1).union(Box(2, -1, 3, 0.5)) == Box(0, -1, 3, 1)


def test_contains_includes_edges():
    outer = Box(0, 0, 4, 2)
    assert outer.contains(Box(0, 0, 4, 2))
    assert not outer.contains(Box(1, 1, 5, 2))


def test_anchors_are_y_up():
    box = Box(0, 0, 4, 2)
    np.testing.assert_allclose(box.anchor("top left"), [0, 2])
    np.testing.assert_allclose(box.anchor("bottom right"), [4, 0])
    np.testing.assert_allclose(box.anchor("top"), [2, 2])
    np.testing.assert_allclose(box.anchor("center"), [2, 1])
