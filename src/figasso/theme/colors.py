"""Colors with light and dark values, their hex and oklab forms, and blends of two colors."""

from dataclasses import dataclass
from typing import Literal

import numpy as np
from numpy.typing import ArrayLike, NDArray

type ColorSet = Literal["light", "dark"]  # which of a theme's two color sets a figure is built on
type ColorSpace = Literal["oklab", "srgb"]  # the color space a blend interpolates in
type ColorValue = str | ArrayLike  # hex, or channels as floats from 0 to 1 or ints from 0 to 255, read by `parse_color`

# the srgb transfer function between stored and linear light, from IEC 61966-2-1:1999
# (https://en.wikipedia.org/wiki/SRGB#Transfer_function_(%22gamma%22))
_SRGB_SLOPE = 12.92  # slope of the straight part near black
_SRGB_KNEE = 0.04045  # stored value where the straight part meets the curve
_LINEAR_KNEE = _SRGB_KNEE / _SRGB_SLOPE  # the same point in linear light, 0.0031308 in the standard
_SRGB_OFFSET = 0.055  # offset that joins the curve to the straight part
_SRGB_GAMMA = 2.4  # exponent of the curve

# oklab's two matrices, from Björn Ottosson, "A perceptual color space for image processing" (2020)
# (https://bottosson.github.io/posts/oklab/), and their inverses
_LINEAR_SRGB_TO_LMS = np.array(  # linear srgb to the eye's long, medium and short cone responses
    [
        [0.4122214708, 0.5363325363, 0.0514459929],
        [0.2119034982, 0.6806995451, 0.1073969566],
        [0.0883024619, 0.2817188376, 0.6299787005],
    ]
)
_LMS_TO_OKLAB = np.array(  # cube-rooted cone responses to oklab lightness, a and b
    [
        [0.2104542553, 0.7936177850, -0.0040720468],
        [1.9779984951, -2.4285922050, 0.4505937099],
        [0.0259040371, 0.7827717662, -0.8086757660],
    ]
)
_LMS_TO_LINEAR_SRGB = np.linalg.inv(_LINEAR_SRGB_TO_LMS)
_OKLAB_TO_LMS = np.linalg.inv(_LMS_TO_OKLAB)


class Color:
    """A color with a light value and, if it differs, a dark value.

    A color first defined in a `Colors` class takes the attribute's name, which resolves it through the theme at build.

    Attributes:
        light: red, green, blue, and alpha of the light value, each 0 to 1
        dark: red, green, blue, and alpha of the dark value, the light value if none was given
        name: attribute name in the `Colors` class holding the color, or `None` for a color made on the spot
    """

    def __init__(self, light: ColorValue, dark: ColorValue | None = None) -> None:
        """Read the values of a color.

        Args:
            light: light value, as hex or channels (see `parse_color`)
            dark: dark value, as hex or channels (see `parse_color`), if it differs from the light value
        """
        self.light = parse_color(light)
        self.dark = self.light if dark is None else parse_color(dark)
        self.name: str | None = None

    def __repr__(self) -> str:
        return f"Color({self.to_hex('light')!r}, dark={self.to_hex('dark')!r}, name={self.name!r})"

    def to_rgba(self, color_set: ColorSet) -> NDArray[np.float64]:
        """Pick the value for a color set.

        Args:
            color_set: set the figure is built in

        Returns:
            red, green, blue, and alpha, each 0 to 1
        """
        return self.light if color_set == "light" else self.dark

    def to_rgba255(self, color_set: ColorSet) -> NDArray[np.uint8]:
        """Write the value for a color set as 8-bit channels.

        Args:
            color_set: set the figure is built in

        Returns:
            red, green, blue, and alpha, each 0 to 255
        """
        return np.round(self.to_rgba(color_set) * 255).astype(np.uint8)

    def to_hex(self, color_set: ColorSet) -> str:
        """Write the value for a color set as hex.

        Args:
            color_set: set the figure is built in

        Returns:
            color as `"#rrggbb"`, or `"#rrggbbaa"` if it is not opaque
        """
        return rgba_to_hex(self.to_rgba(color_set))


@dataclass(frozen=True, slots=True)
class Mix:
    """Two colors blended, so a mix toward a named color follows it in each color set.

    Attributes:
        a: base color, or a color value
        b: color mixed in, or a color value
        fraction: how much of `b`, from 0 (all `a`) to 1 (all `b`)
        space: color space the blend interpolates in
    """

    a: Color | ColorValue
    b: Color | ColorValue
    fraction: float
    space: ColorSpace = "oklab"

    def __post_init__(self) -> None:
        if not 0 <= self.fraction <= 1:
            raise ValueError(f"expected a fraction from 0 to 1, got {self.fraction}")


def parse_color(value: ColorValue) -> NDArray[np.float64]:
    """Read a color given as hex, or as red, green, blue, and optionally alpha channels.

    Integer channels run from 0 to 255, as in 8-bit images, and float channels from 0 to 1, as in matplotlib. A single
    float makes every channel 0 to 1, so `(1.0, 0, 0)` is red while `(1, 0, 0)` is nearly black.

    Args:
        value: color as `"#rrggbb"` or `"#rrggbbaa"`, or as 3 or 4 channels in any array-like

    Returns:
        red, green, blue, and alpha, each 0 to 1

    Raises:
        ValueError: if `value` is not a hex string of either form, not 3 or 4 channels, or has a channel out of range
    """
    if isinstance(value, str):
        if len(value) not in (7, 9) or value[0] != "#":
            raise ValueError(f"expected a hex color as '#rrggbb' or '#rrggbbaa', got {value!r}")
        value = [int(value[i : i + 2], 16) for i in range(1, len(value), 2)]  # read as integer channels below
    channels = np.asarray(value)
    if channels.shape not in ((3,), (4,)):
        raise ValueError(f"expected 3 or 4 channels, got shape {channels.shape}")
    top = 255 if np.issubdtype(channels.dtype, np.integer) else 1
    if not np.all((channels >= 0) & (channels <= top)):
        raise ValueError(f"expected channels from 0 to {top}, got {value!r}")
    rgba = channels.astype(np.float64) / top
    rgba = np.append(rgba, 1.0) if len(rgba) == 3 else rgba
    rgba.setflags(write=False)  # `to_rgba` hands this array out, so editing it must not change the color
    return rgba


def rgba_to_hex(rgba: NDArray[np.float64]) -> str:
    """Write a color as hex, clipping each channel 0 to 1.

    Args:
        rgba: red, green, blue, and alpha

    Returns:
        color as `"#rrggbb"`, or `"#rrggbbaa"` if it is not opaque
    """
    channels = [round(c * 255) for c in np.clip(rgba, 0, 1).tolist()]
    return "#" + "".join(f"{c:02x}" for c in (channels if channels[3] < 255 else channels[:3]))


def srgb_to_oklab(rgb: NDArray[np.float64]) -> NDArray[np.float64]:
    """Convert srgb colors to oklab.

    Args:
        rgb: srgb channels, each 0 to 1, shape `(..., 3)`

    Returns:
        oklab lightness, a, and b, shape `(..., 3)`
    """
    linear = np.where(rgb <= _SRGB_KNEE, rgb / _SRGB_SLOPE, ((rgb + _SRGB_OFFSET) / (1 + _SRGB_OFFSET)) ** _SRGB_GAMMA)
    return np.cbrt(linear @ _LINEAR_SRGB_TO_LMS.T) @ _LMS_TO_OKLAB.T


def oklab_to_srgb(lab: NDArray[np.float64]) -> NDArray[np.float64]:
    """Convert oklab colors to srgb, clipped to the srgb gamut.

    Args:
        lab: oklab lightness, a, and b, shape `(..., 3)`

    Returns:
        srgb channels, each 0 to 1, shape `(..., 3)`
    """
    linear = np.clip(((lab @ _OKLAB_TO_LMS.T) ** 3) @ _LMS_TO_LINEAR_SRGB.T, 0, 1)
    return np.where(
        linear <= _LINEAR_KNEE, linear * _SRGB_SLOPE, (1 + _SRGB_OFFSET) * linear ** (1 / _SRGB_GAMMA) - _SRGB_OFFSET
    )


def mix_rgba(a: NDArray[np.float64], b: NDArray[np.float64], fraction: float, space: ColorSpace) -> NDArray[np.float64]:
    """Blend two colors as css `color-mix` does, with alpha premultiplied.

    Args:
        a: red, green, blue, and alpha of the base color
        b: red, green, blue, and alpha of the color mixed in
        fraction: how much of `b`, from 0 to 1
        space: color space the blend interpolates in

    Returns:
        red, green, blue, and alpha of the blend
    """
    alpha = (1 - fraction) * a[3] + fraction * b[3]
    if alpha == 0:
        return np.zeros(4)
    channels_a, channels_b = (srgb_to_oklab(a[:3]), srgb_to_oklab(b[:3])) if space == "oklab" else (a[:3], b[:3])
    mixed = ((1 - fraction) * a[3] * channels_a + fraction * b[3] * channels_b) / alpha
    return np.append(oklab_to_srgb(mixed) if space == "oklab" else mixed, alpha)


class Colors:
    """The color names of a project, each with its light and, if it differs, dark value.

    Subclass it to add names or override the base ones. A theme holds the subclass itself, never an instance, and every
    named color resolves through it, so an override reaches figasso's own plots too. A color named in a class the theme
    does not hold cannot be resolved, so every named color belongs in the theme's subclass.

    Attributes:
        fg: text, axes, and anything drawn without a color
        bg: background
        muted: secondary text and marks
        grid: grid lines
    """

    fg = Color("#000000", dark="#ffffff")
    bg = Color("#ffffff", dark="#1e1e1e")
    muted = Color("#6b6b6b", dark="#a6a6a6")
    grid = Color("#d9d9d9", dark="#3d3d3d")

    def __init_subclass__(cls) -> None:
        _name_colors(cls)

    @classmethod
    def resolve(cls, color: Color | Mix | ColorValue, color_set: ColorSet) -> NDArray[np.float64]:
        """Find the value of a color, a blend, or a literal in one color set.

        Args:
            color: color to resolve, where a named color is looked up on this class, so overrides win
            color_set: set the figure is built in

        Returns:
            red, green, blue, and alpha, each 0 to 1

        Raises:
            ValueError: if a named color is not on this class
        """
        if isinstance(color, Mix):
            a, b = cls.resolve(color.a, color_set), cls.resolve(color.b, color_set)
            return mix_rgba(a, b, color.fraction, color.space)
        if isinstance(color, Color):
            if color.name is None:
                return color.to_rgba(color_set)
            try:
                named: Color = getattr(cls, color.name)
            except AttributeError:
                raise ValueError(
                    f"{color.name!r} is not a color in {cls.__name__}; define it there, or use a color value"
                ) from None
            return named.to_rgba(color_set)
        return parse_color(color)


def _name_colors(cls: type[Colors]) -> None:
    """Give each color first defined in a `Colors` class the name of its attribute.

    Args:
        cls: `Colors` or a subclass, just defined
    """
    for name, value in vars(cls).items():
        if isinstance(value, Color) and value.name is None:  # an alias, such as `accent = Colors.fg`, keeps its name
            value.name = name


_name_colors(Colors)  # `__init_subclass__` only runs for subclasses
