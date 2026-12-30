"""Text set as glyph outlines at a fixed size, aligned to a canvas point."""

import xml.etree.ElementTree as ET
from dataclasses import KW_ONLY, dataclass, replace
from typing import Literal, Self, override

from numpy.typing import ArrayLike

from figasso.geometry import Affine, Box, Length, Units, em
from figasso.svg import Emit, Node
from figasso.svg.paint import paint_attrs
from figasso.text.typeset import Typeset, typeset
from figasso.theme import Color, Colors, ColorValue, Mix, Theme

type HAlign = Literal["left", "center", "right"]  # which edge of the box, or its center, sits on the anchor
type VAlign = Literal["top", "cap", "baseline", "bottom"]  # which line of the box sits on the anchor


@dataclass(slots=True)
class Text(Node):
    """Typst markup set as glyph outlines at a fixed size, aligned to a canvas point.

    The glyphs are laid out in a y-up pt frame around the anchor. Like `Use`, the text keeps its size and stays upright
    under any transform, which moves only the anchor, so its bounds are the anchor and its size in pt comes from
    `extent`. It is typeset once units are known, at emit or when layout measures it.

    Attributes:
        markup: typst markup, such as `"number of photons"` or `"$10^(-2)$"`
        at: canvas point the text is aligned to
        size: font size
        ha: which edge of the box, or its center, sits on the anchor horizontally
        va: which line sits on the anchor vertically: the box's top, the capitals' tops, the first baseline, or the
            box's bottom
        angle: rotation about the anchor in radians, counterclockwise, such as `90 * deg` for a y axis label
        fill: color of the glyphs, and of rules such as fraction bars
    """

    markup: str
    _: KW_ONLY
    at: ArrayLike
    size: Length = 1 * em
    ha: HAlign = "left"
    va: VAlign = "baseline"
    angle: float = 0.0
    fill: Color | Mix | ColorValue = Colors.fg

    @override
    def bounds(self) -> Box:
        return Box.around(self.at)

    @override
    def transformed(self, affine: Affine) -> Self:
        return replace(self, at=affine.points(self.at)[0])

    def extent(self, units: Units, theme: Theme) -> Box:
        """Find the box of the text in pt around its anchor, turned with the text.

        Args:
            units: size of each relative unit in pt
            theme: theme whose fonts and preamble the text is set in

        Returns:
            box around the text, in a y-up pt frame whose origin is the anchor
        """
        glyphs, shift = self._typeset(units, theme)
        corners = [(x, y) for x in (0.0, glyphs.width) for y in (glyphs.bottom, glyphs.top)]
        return Box.around((Affine.rotate(self.angle) @ shift).points(corners))

    @override
    def _emit(self, ctx: Emit) -> ET.Element:
        glyphs, shift = self._typeset(ctx.units, ctx.theme)

        # the group turns the text about its anchor on the page, where y points down, so the angle is negated
        to_anchor = Affine.translate(*ctx.to_page.points(self.at)[0]) @ Affine.rotate(-self.angle)
        paint = paint_attrs("fill", self.fill, ctx)
        element = ctx.element("g", {"transform": ctx.matrix(to_anchor)} | paint | {"color": paint["fill"]})
        inner = ctx.with_page(Affine.scale(1, -1) @ shift)  # the y-up pt frame to the group's y-down one
        element.extend(node.emit(inner) for node in glyphs.nodes)
        return element

    def _typeset(self, units: Units, theme: Theme) -> tuple[Typeset, Affine]:
        """Typeset the markup, and find the shift that aligns its box to the anchor.

        Args:
            units: size of each relative unit in pt
            theme: theme whose fonts and preamble the text is set in

        Returns:
            glyphs and metrics, and the shift from their baseline frame to one whose origin is the anchor, in pt
        """
        glyphs = typeset(self.markup, self.size.to_pt(units), theme.font, theme.math_font, theme.preamble)
        dx = {"left": 0.0, "center": -glyphs.width / 2, "right": -glyphs.width}[self.ha]
        dy = {"top": -glyphs.top, "cap": -glyphs.cap, "baseline": 0.0, "bottom": -glyphs.bottom}[self.va]
        return glyphs, Affine.translate(dx, dy)
