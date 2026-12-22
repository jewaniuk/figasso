"""The context elements are written with, and the number format every coordinate shares."""

import hashlib
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field, replace

import numpy as np
from numpy.typing import ArrayLike, NDArray

from figasso.geometry import Affine, Length, Units
from figasso.theme import ColorSet, Theme

MATRIX_DECIMALS = 6  # digits kept in a matrix's linear part, which rotations need finer than coordinates


def format_numbers(values: ArrayLike, *, decimals: int) -> NDArray[np.str_]:
    """Write numbers as svg text in one pass, rounded and without trailing zeroes.

    Args:
        values: numbers of any shape
        decimals: digits kept after the point

    Returns:
        text of each number, in the shape of `values`
    """
    rounded = np.round(np.asarray(values, dtype=np.float64), decimals) + 0.0  # adding 0.0 turns -0.0 into 0.0
    text = np.char.mod(f"%.{decimals}f", rounded)
    return np.char.rstrip(np.char.rstrip(text, "0"), ".") if decimals > 0 else text


@dataclass(slots=True, kw_only=True)
class Emit:
    """What every element needs to write itself as svg, and the defs the figure collects.

    Attributes:
        to_page: map from the y-up canvas to the y-down page in pt
        units: size of each relative unit in pt
        theme: theme the figure is built with
        color_set: which of the theme's color sets is written
        css_vars: whether named colors are written as css variables rather than values
        prefix: id prefix of the figure, so several figures share one page
        decimals: digits kept after the point of every number, in pt
    """

    to_page: Affine
    units: Units
    prefix: str
    theme: Theme = field(default_factory=Theme)
    color_set: ColorSet = "light"
    css_vars: bool = False
    decimals: int = 2
    _defs: dict[bytes, ET.Element] = field(default_factory=dict, init=False)  # each def by its content

    def numbers(self, values: ArrayLike) -> NDArray[np.str_]:
        """Write numbers as svg text, rounded to the context's decimals.

        Args:
            values: numbers of any shape, in pt

        Returns:
            text of each number, in the shape of `values`
        """
        return format_numbers(values, decimals=self.decimals)

    def number(self, value: float) -> str:
        """Write one number as svg text.

        Args:
            value: number in pt

        Returns:
            text of the number
        """
        return str(self.numbers(value))

    def matrix(self, affine: Affine) -> str:
        """Write a transform as svg's `matrix(a b c d e f)`.

        Args:
            affine: transform from its own coordinates to the page, in pt

        Returns:
            transform attribute value
        """
        linear = format_numbers([affine.a, affine.b, affine.c, affine.d], decimals=MATRIX_DECIMALS)
        shift = self.numbers([affine.e, affine.f])
        return f"matrix({' '.join([*linear, *shift])})"

    def with_page(self, to_page: Affine) -> Emit:
        """Copy the context to draw through another map, sharing its defs, as fixed-size content and tiles need.

        Args:
            to_page: map the copy draws through

        Returns:
            copy of the context
        """
        ctx = replace(self, to_page=to_page)
        ctx._defs = self._defs
        return ctx

    def pt(self, length: Length) -> float:
        """Convert a length to pt with the context's units.

        Args:
            length: length to convert

        Returns:
            length in pt
        """
        return length.to_pt(self.units)

    def id(self, name: str) -> str:
        """Give a name the figure's prefix.

        Args:
            name: id within the figure

        Returns:
            id unique on the page
        """
        return f"{self.prefix}-{name}"

    def prefix_ids(self, attrs: dict[str, str]) -> dict[str, str]:
        """Give the figure's prefix to the ids in hand-written attributes, and to every reference to one.

        Args:
            attrs: attributes as written by hand

        Returns:
            attributes with `id`, a `#id` in `href`, and every `url(#id)` prefixed
        """
        prefixed = {}
        for name, value in attrs.items():
            if name == "id":
                value = self.id(value)
            elif name == "href" and value.startswith("#"):
                value = f"#{self.id(value[1:])}"
            prefixed[name] = value.replace("url(#", f"url(#{self.prefix}-")
        return prefixed

    def define(self, element: ET.Element) -> str:
        """Add an element to the defs, once per content, and give its id.

        Args:
            element: def, such as a gradient, without an id unless written by hand

        Returns:
            id of the def, made from its tag and content so it is the same on every build, unless it has its own
        """
        key = ET.tostring(element)
        if key not in self._defs:
            if "id" not in element.attrib:  # hand-written defs keep the id they were given
                element.set("id", self.id(f"{element.tag}-{hashlib.sha1(key).hexdigest()[:8]}"))
            self._defs[key] = element
        return self._defs[key].attrib["id"]

    def defs(self) -> list[ET.Element]:
        """List the defs added so far, in the order they were first added.

        Returns:
            every def
        """
        return list(self._defs.values())

    @staticmethod
    def element(tag: str, attrs: dict[str, str]) -> ET.Element:
        """Make an svg element, moving any value that uses a css variable into its `style`.

        Presentation attributes do not take `var()` in every browser, while `style` does.

        Args:
            tag: element tag
            attrs: attributes, presentation attributes included

        Returns:
            element with plain attributes and, if any value uses a css variable, a `style`
        """
        style = ";".join(f"{name}:{value}" for name, value in attrs.items() if "var(" in value)
        element = ET.Element(tag, {name: value for name, value in attrs.items() if "var(" not in value})
        if style:
            element.set("style", style)
        return element
