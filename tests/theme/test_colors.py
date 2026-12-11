"""Reading and writing colors, naming them in a class, resolving them per color set, and blending them."""

from dataclasses import dataclass

import numpy as np
import pytest

from figasso.theme import Color, Colors, Mix
from figasso.theme.colors import mix_rgba, parse_color, rgba_to_hex


def test_hex_round_trip():
    for text in ["#e89145", "#00000000", "#6ce4bd80"]:
        assert rgba_to_hex(parse_color(text)) == text


def test_ints_are_0_to_255_and_floats_0_to_1():
    assert rgba_to_hex(parse_color((232, 145, 69))) == "#e89145"
    assert rgba_to_hex(parse_color(np.array([255, 0, 0, 128], dtype=np.uint8))) == "#ff000080"
    assert rgba_to_hex(parse_color((1.0, 0, 0))) == "#ff0000"
    assert rgba_to_hex(parse_color((1, 0, 0))) == "#010000"


@pytest.mark.parametrize(
    "value", ["#fff", "e89145", (1.0, 0.5), (300, 0, 0), (1.5, 0.2, 0.1), (-0.1, 0.0, 0.0), (float("nan"), 0.0, 0.0)]
)
def test_bad_value_raises(value):
    with pytest.raises(ValueError):
        _ = parse_color(value)


def test_color_converts_to_every_form():
    color = Color((232, 145, 69))
    assert color.to_hex("light") == "#e89145"
    np.testing.assert_allclose(color.to_rgba("light"), [232 / 255, 145 / 255, 69 / 255, 1])
    np.testing.assert_array_equal(color.to_rgba255("light"), [232, 145, 69, 255])


def test_color_values_cannot_be_edited():
    with pytest.raises(ValueError):
        Color("#e89145").to_rgba("light")[0] = 0


def test_dark_falls_back_to_light():
    assert Color("#e89145").to_hex("dark") == "#e89145"
    assert Color("#ffffff", dark="#1e1e1e").to_hex("dark") == "#1e1e1e"


def test_class_attribute_takes_its_name():
    class Mine(Colors):
        pump = Color("#e89145")

    assert Mine.pump.name == "pump"
    assert Color("#e89145").name is None


def test_reusing_a_named_color_keeps_its_name():
    @dataclass
    class Line:
        stroke: Color = Colors.fg

    class Mine(Colors):
        accent = Colors.fg  # an alias

    assert Colors.fg.name == "fg"
    assert rgba_to_hex(Mine.resolve(Line().stroke, "light")) == "#000000"


def test_colors_outside_a_colors_class_stay_unnamed():
    class Extra:
        laser = Color("#ff0000")

    assert Extra.laser.name is None


def test_names_resolve_per_set_through_the_theme_class():
    class Mine(Colors):
        signal = Color("#6ce4bd", dark="#5fd3c6")
        bg = Color("#fafafa", dark="#101010")  # overrides the base

    assert rgba_to_hex(Mine.resolve(Mine.signal, "dark")) == "#5fd3c6"
    assert rgba_to_hex(Mine.resolve(Colors.bg, "light")) == "#fafafa"  # the base reference finds the override
    assert rgba_to_hex(Mine.resolve(Colors.fg, "dark")) == "#ffffff"  # not overridden, so the base value
    assert rgba_to_hex(Mine.resolve("#ff0000", "dark")) == "#ff0000"  # a literal is the same in both sets


def test_name_missing_from_the_theme_class_raises():
    class Extra(Colors):
        laser = Color("#ff0000")

    with pytest.raises(ValueError):
        _ = Colors.resolve(Extra.laser, "light")


def test_mix_fraction_out_of_range_raises():
    with pytest.raises(ValueError):
        _ = Mix("#ff0000", "#0000ff", 1.5)


def test_mix_resolves_per_set():
    mix = Mix("#000000", Colors.bg, 1.0)
    assert rgba_to_hex(Colors.resolve(mix, "light")) == "#ffffff"
    assert rgba_to_hex(Colors.resolve(mix, "dark")) == "#1e1e1e"


@pytest.mark.parametrize(
    ("a", "b", "fraction", "space", "expected"),
    [  # expected values from fatplotlib's `mix_colours`
        ("#e89145", "#ffffff", 0.3, "oklab", "#f1b382"),
        ("#6ce4bd", "#1e1e1e", 0.7, "oklab", "#385349"),
        ("#ff0000", "#0000ff", 0.5, "srgb", "#800080"),
        ("#ff000080", "#00ff00", 0.25, "oklab", "#dd9500a0"),
    ],
)
def test_mix_matches_fatplotlib(a, b, fraction, space, expected):
    assert rgba_to_hex(mix_rgba(parse_color(a), parse_color(b), fraction, space)) == expected
