"""Arithmetic on lengths, and their conversion to pt."""

import pytest

from figasso.geometry import Length, Units, em, inch, mm, pt


def test_mixed_sum_keeps_each_part():
    assert 2 * pt + 0.5 * em + 1 * inch == Length(pt=74.0, em=0.5)


def test_sum_starts_from_zero():
    assert sum([1 * pt, 2 * em, 3 * pt]) == Length(pt=4.0, em=2.0)


def test_bare_number_raises():
    with pytest.raises(TypeError):
        _ = 1 * pt + 2


def test_to_pt():
    units = Units(canvas=10.0, em=8.0)
    assert (2 * pt + 1 * em + Length(canvas=0.5)).to_pt(units) == 15.0
    assert (25.4 * mm).to_pt(units) == pytest.approx(72.0)
