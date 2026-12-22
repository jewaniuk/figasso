"""The `<svg>` root a figure is written into."""

import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

from figasso.svg.emit import Emit
from figasso.svg.node import Node

SVG_NAMESPACE = "http://www.w3.org/2000/svg"


@dataclass(slots=True, kw_only=True)
class Svg:
    """The root of a figure's svg, a page with its size in pt.

    Attributes:
        width: page width in pt
        height: page height in pt
        children: elements drawn on the page, first at the back
    """

    width: float
    height: float
    children: list[Node] = field(default_factory=list)

    def emit(self, ctx: Emit) -> ET.Element:
        """Write the page as svg, with the defs its children use first.

        Args:
            ctx: context the figure is written with

        Returns:
            `<svg>` element
        """
        width, height = ctx.number(self.width), ctx.number(self.height)
        root = ET.Element(
            "svg", xmlns=SVG_NAMESPACE, width=f"{width}pt", height=f"{height}pt", viewBox=f"0 0 {width} {height}"
        )
        root.extend(child.emit(ctx) for child in self.children)  # emitted first, as children add the defs
        if defs := ctx.defs():
            defs_element = ET.Element("defs")
            defs_element.extend(defs)
            root.insert(0, defs_element)
        return root
