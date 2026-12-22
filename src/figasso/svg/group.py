"""Groups of elements drawn under one transform, and links."""

import xml.etree.ElementTree as ET
from dataclasses import dataclass, field, replace
from functools import reduce
from typing import Self, override

from figasso.geometry import Affine, Box
from figasso.svg.emit import Emit
from figasso.svg.node import Node


@dataclass(slots=True, kw_only=True)
class Group(Node):
    """Elements drawn together under one transform.

    A baked transform is multiplied into the children's points as they are written, so bounds stay exact and fixed
    stroke widths are untouched. A live one is written as the group's own `transform`, so anim can change it, and
    scales strokes like any svg transform.

    Attributes:
        children: elements in the group, painted in order, so later ones cover earlier ones
        transform: transform the children are drawn through, in canvas units
        live: whether the transform is written on the group rather than baked into the children
        clip: element whose shape clips the children, under the same transform, or `None` for none
    """

    children: list[Node] = field(default_factory=list)
    transform: Affine = field(default_factory=Affine)
    live: bool = False
    clip: Node | None = None

    @override
    def bounds(self) -> Box | None:
        boxes = [box for child in self.children if (box := child.transformed(self.transform).bounds()) is not None]
        if not boxes:
            return None

        box = reduce(Box.union, boxes)
        if self.clip is None:
            return box
        clip = self.clip.transformed(self.transform).bounds()
        return None if clip is None else box.intersection(clip)

    @override
    def transformed(self, affine: Affine) -> Self:
        return replace(self, transform=affine @ self.transform)

    @override
    def _emit(self, ctx: Emit) -> ET.Element:
        baked = Affine() if self.live else self.transform  # what the children's points are multiplied through
        attrs = {}
        if self.live:
            # the transform acts in the y-up canvas, so it is conjugated by the page map to act the same on the page
            attrs["transform"] = ctx.matrix(ctx.to_page @ self.transform @ ctx.to_page.inverse())
        if self.clip is not None:
            clip = ET.Element("clipPath")
            clip.append(self.clip.transformed(baked).emit(ctx))
            attrs["clip-path"] = f"url(#{ctx.define(clip)})"
        element = ctx.element("g", attrs)
        element.extend(child.transformed(baked).emit(ctx) for child in self.children)
        return element


@dataclass(slots=True, kw_only=True)
class Link(Group):
    """A group that is a hyperlink, so clicking any of its children opens the link.

    Attributes:
        href: url the link opens, or `#id` for an element on the page
    """

    href: str

    @override
    def _emit(self, ctx: Emit) -> ET.Element:
        element = super()._emit(ctx)
        element.tag = "a"
        element.set("href", ctx.prefix_ids({"href": self.href})["href"])  # `#id` gets the prefix like every id
        return element
