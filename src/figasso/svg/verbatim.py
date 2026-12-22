"""Plain svg for whatever the typed elements do not cover, read from markup or a file and placed on the canvas."""

import warnings
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Self, override

import numpy as np
from numpy.typing import ArrayLike, NDArray

from figasso.geometry import Affine, Box, as_points
from figasso.svg.emit import Emit
from figasso.svg.node import Node
from figasso.svg.root import SVG_NAMESPACE

XLINK_NAMESPACE = "http://www.w3.org/1999/xlink"  # svg 1.1's namespace for `href`
XML_NAMESPACE = "http://www.w3.org/XML/1998/namespace"  # holds `xml:space`, which text needs
DROPPED_TAGS = ("metadata",)  # svg elements that only describe the file
ROOT_ATTRS = ("width", "height", "viewBox", "x", "y", "version", "baseProfile", "preserveAspectRatio")  # place the root


@dataclass(slots=True)
class Element:
    """A plain svg element, written as given apart from the figure's prefix on ids and references to them.

    Attributes:
        tag: svg tag, such as `text` or `marker`
        attrs: attributes of the element
        children: elements and text inside it, in order
    """

    tag: str
    attrs: dict[str, str] = field(default_factory=dict)
    children: list[Element | str] = field(default_factory=list)

    @classmethod
    def parse(cls, markup: str) -> Element:
        """Read svg markup with one root element.

        Args:
            markup: svg markup, with or without the svg namespace

        Returns:
            root element, with everything inside it
        """
        return cls._from_tree(ET.fromstring(markup))

    def find(self, element_id: str) -> Element | None:
        """Find the element with an id, this one or any inside it, so it can be restyled.

        Args:
            element_id: id as written, without the figure's prefix

        Returns:
            first element with the id, or `None` if there is none
        """
        if self.attrs.get("id") == element_id:
            return self
        children = (child.find(element_id) for child in self.children if isinstance(child, Element))
        return next((found for found in children if found is not None), None)

    @classmethod
    def _from_tree(cls, tree: ET.Element) -> Element:
        """Copy an ElementTree element and everything inside it.

        Args:
            tree: parsed element

        Returns:
            element without the svg namespace, metadata, or anything an editor adds in a namespace of its own
        """
        children: list[Element | str] = [tree.text] if tree.text else []
        for child in tree:
            if _kept(child):
                children.append(cls._from_tree(child))
            if child.tail:  # text after a child, before the next
                children.append(child.tail)

        attrs = {}
        for name, value in tree.attrib.items():
            if name == f"{{{XLINK_NAMESPACE}}}href":
                attrs["href"] = value
            elif not name.startswith("{") or name.startswith(f"{{{XML_NAMESPACE}}}"):
                attrs[name] = value
        return cls(_svg_tag(tree.tag) or tree.tag, attrs, children)

    def emit(self, ctx: Emit) -> ET.Element:
        """Write the element as svg.

        Args:
            ctx: context the figure is written with, for its id prefix

        Returns:
            svg element
        """
        element = ET.Element(self.tag, ctx.prefix_ids(self.attrs))
        for child in self.children:
            if isinstance(child, Element):
                element.append(child.emit(ctx))
            elif len(element):  # elementtree keeps text after a child as that child's tail
                element[-1].tail = (element[-1].tail or "") + child
            else:
                element.text = (element.text or "") + child
        return element


@dataclass(slots=True, kw_only=True)
class Verbatim(Node):
    """Plain svg placed in a box on the canvas, with any defs it brings.

    The content is y-down in its own units. Its `view` box is stretched to fill the box, through a positioning `<g>`,
    so the content scales with the figure. Defs are written once in the figure's defs and keep their ids, so a
    hand-written marker or gradient can be referred to from anywhere, `attrs` included. A verbatim with defs but no
    content draws nothing and needs no box.

    Attributes:
        content: elements drawn, first at the back
        defs: elements added to the figure's defs, such as markers
        at: bottom left corner of the box in canvas units, or `None` if there is no content
        size: width and height of the box in canvas units, or `None` if there is no content
        view: content's own coordinates that fill the box, as y-down `(x, y, width, height)`, or `None` for
            `(0, 0, *size)`
        transform: transform the box is drawn through, in canvas units
    """

    content: list[Element] = field(default_factory=list)
    defs: list[Element] = field(default_factory=list)
    at: ArrayLike | None = None
    size: tuple[float, float] | None = None
    view: tuple[float, float, float, float] | None = None
    transform: Affine = field(default_factory=Affine)

    @classmethod
    def read(
        cls, path: str | Path, *, at: ArrayLike, width: float | None = None, height: float | None = None
    ) -> Verbatim:
        """Read an svg file to place on the canvas, with its viewBox filling the box.

        Give a width or a height, and the other follows the file's aspect ratio. Hand-written css in `<style>` is kept
        but not scoped to the figure, so it can restyle the rest of the page.

        Args:
            path: svg file, with a viewBox or a width and height in px
            at: bottom left corner of the box in canvas units
            width: width of the box in canvas units, or `None` to follow the height
            height: height of the box in canvas units, or `None` to follow the width

        Returns:
            verbatim holding the file's elements

        Raises:
            ValueError: if neither a width nor a height is given
        """
        root = ET.parse(path).getroot()
        if "viewBox" in root.attrib:
            vx, vy, vw, vh = (float(value) for value in root.attrib["viewBox"].replace(",", " ").split())
        else:
            vx, vy = 0.0, 0.0
            vw, vh = (float(root.attrib[name].removesuffix("px")) for name in ("width", "height"))
        if width is None:
            if height is None:
                raise ValueError("an svg file is placed by a width or a height in canvas units")
            width = height * vw / vh
        elif height is None:
            height = width * vh / vw
        if any(_svg_tag(element.tag) == "style" for element in root.iter()):
            warnings.warn(f"{path} has a <style>, which is not scoped to the figure", stacklevel=2)

        # the root's paint and style are inherited by everything in it, so they move to a group
        body = Element._from_tree(root)
        body.tag = "g"
        body.attrs = {name: value for name, value in body.attrs.items() if name not in ROOT_ATTRS}
        return cls(
            content=[body],
            at=at,
            size=(width, height),
            view=(vx, vy, vw, vh),
        )

    def find(self, element_id: str) -> Element | None:
        """Find the element with an id in the content or the defs, so it can be restyled.

        Args:
            element_id: id as written, without the figure's prefix

        Returns:
            first element with the id, or `None` if there is none
        """
        found = (element.find(element_id) for element in [*self.content, *self.defs])
        return next((element for element in found if element is not None), None)

    @override
    def bounds(self) -> Box | None:
        if not self.content:
            return None
        _, corners = self._placement()
        return Box.around(self.transform.points(corners))

    @override
    def transformed(self, affine: Affine) -> Self:
        return replace(self, transform=affine @ self.transform)

    @override
    def _emit(self, ctx: Emit) -> ET.Element:
        for definition in self.defs:
            ctx.define(definition.emit(ctx))
        element = ET.Element("g")
        if self.content:
            frame, _ = self._placement()
            element.set("transform", ctx.matrix(ctx.to_page @ self.transform @ frame))
            element.extend(child.emit(ctx) for child in self.content)
        return element

    def _placement(self) -> tuple[Affine, NDArray[np.float64]]:
        """Find where the content goes on the canvas.

        Returns:
            map from the content's own coordinates to the canvas, and the corners of the box

        Raises:
            ValueError: if the content has no `at` and `size` to be placed by
        """
        if self.at is None or self.size is None:
            raise ValueError("verbatim content needs `at` and `size` to be placed")
        (x, y), (width, height) = as_points(self.at)[0], self.size
        vx, vy, vw, vh = self.view or (0.0, 0.0, width, height)

        # y-down view to y-up box: the view's top edge `vy` lands on the box's top edge
        frame = Affine.translate(x, y + height) @ Affine.scale(width / vw, -height / vh) @ Affine.translate(-vx, -vy)
        corners = np.array([(x, y), (x + width, y), (x, y + height), (x + width, y + height)])
        return frame, corners


def _svg_tag(tag: str) -> str | None:
    """Find an svg element's tag without the svg namespace.

    Args:
        tag: tag as parsed, with any namespace in braces

    Returns:
        bare tag, or `None` if it is in another namespace
    """
    if tag.startswith(f"{{{SVG_NAMESPACE}}}"):
        return tag.removeprefix(f"{{{SVG_NAMESPACE}}}")
    return None if tag.startswith("{") else tag


def _kept(tree: ET.Element) -> bool:
    """Check whether a parsed element is drawn, rather than metadata or an editor's own.

    Args:
        tree: parsed element

    Returns:
        whether the element is kept
    """
    tag = _svg_tag(tree.tag)
    return tag is not None and tag not in DROPPED_TAGS
