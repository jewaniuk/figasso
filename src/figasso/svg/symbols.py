"""Content drawn at a fixed size, defined once and placed at canvas points."""

import xml.etree.ElementTree as ET
from dataclasses import dataclass, field, replace
from typing import Self, override

from numpy.typing import ArrayLike

from figasso.geometry import Affine, Box, Length, pt
from figasso.svg.emit import Emit
from figasso.svg.node import Node


@dataclass(slots=True, kw_only=True)
class Symbol:
    """Elements drawn at a fixed size, defined once and placed with `Use`, such as scatter markers.

    The children are drawn in a y-up frame whose origin is where the symbol is placed, and whose unit is `unit`. It is
    written as a `<g>` in the defs, since `<symbol>` brings a viewport that some renderers clip to.

    Attributes:
        children: elements of the symbol
        unit: length of one unit of the children's coordinates, such as `1 * em` to grow with the text
    """

    children: list[Node] = field(default_factory=list)
    unit: Length = pt

    def define(self, ctx: Emit) -> str:
        """Add the symbol to the defs.

        Args:
            ctx: context the figure is written with

        Returns:
            id of the symbol
        """
        size = ctx.pt(self.unit)
        inner = ctx.with_page(Affine.scale(size, -size))  # y-up units to y-down pt, about the origin
        element = ET.Element("g")
        element.extend(child.emit(inner) for child in self.children)
        return ctx.define(element)


@dataclass(slots=True, kw_only=True)
class Use(Node):
    """A symbol placed at a canvas point, keeping its size and orientation under any transform.

    Its bounds are its point, since its size is fixed and so takes no room in canvas units.

    Attributes:
        symbol: symbol to place
        at: canvas point the symbol's origin goes to
    """

    symbol: Symbol
    at: ArrayLike

    @override
    def bounds(self) -> Box:
        return Box.around(self.at)

    @override
    def transformed(self, affine: Affine) -> Self:
        return replace(self, at=affine.points(self.at)[0])

    @override
    def _emit(self, ctx: Emit) -> ET.Element:
        (x, y) = ctx.to_page.points(self.at)[0]
        attrs = {"href": f"#{self.symbol.define(ctx)}"} | dict(zip(("x", "y"), ctx.numbers([x, y])))
        return ctx.element("use", attrs)
