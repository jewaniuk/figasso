"""The base every svg element class shares."""

import xml.etree.ElementTree as ET
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Self

from figasso.geometry import Affine, Box
from figasso.svg.emit import Emit


@dataclass(slots=True, kw_only=True)
class Node(ABC):
    """An svg element drawn in the y-up canvas, which knows its bounds and writes itself.

    Attributes:
        id: id within the figure, written with the figure's prefix, or `None` for none
        title: short name of the element, shown as a tooltip and read by screen readers, or `None` for none
        desc: longer description of the element for screen readers, or `None` for none
        attrs: svg attributes written on the element as given, overriding the ones it writes itself, with ids and
            references to them prefixed
    """

    id: str | None = None
    title: str | None = None
    desc: str | None = None
    attrs: dict[str, str] = field(default_factory=dict)

    @abstractmethod
    def bounds(self) -> Box | None:
        """Find the geometric box of the element in canvas units, without stroke effects.

        Returns:
            bounding box, or `None` if the element draws nothing
        """

    @abstractmethod
    def transformed(self, affine: Affine) -> Self:
        """Copy the element with its points mapped through a transform.

        Args:
            affine: transform in canvas units

        Returns:
            transformed copy
        """

    def emit(self, ctx: Emit) -> ET.Element:
        """Write the element as svg, with the id, title, description and attributes any element may carry.

        Args:
            ctx: context the figure is written with

        Returns:
            svg element, with page coordinates in pt
        """
        element = self._emit(ctx)
        if self.id is not None:
            element.attrib = {"id": ctx.id(self.id), **element.attrib}  # first, so it reads first
        for tag, text in (("desc", self.desc), ("title", self.title)):  # svg wants the title as the first child
            if text is not None:
                child = ET.Element(tag)
                child.text = text
                element.insert(0, child)
        if self.attrs:
            attrs = ctx.prefix_ids(self.attrs)

            # a property in `style` beats the attribute, so a css variable color would hide an override
            style = [entry for entry in element.attrib.pop("style", "").split(";") if entry]
            kept = [entry for entry in style if entry.partition(":")[0] not in attrs]
            if "style" in attrs:
                kept.append(attrs.pop("style"))  # added last, since a later declaration wins
            if kept:
                element.set("style", ";".join(kept))
            element.attrib.update(attrs)
        return element

    @abstractmethod
    def _emit(self, ctx: Emit) -> ET.Element:
        """Write what is particular to the element, which `emit` completes.

        Args:
            ctx: context the figure is written with

        Returns:
            svg element, with page coordinates in pt
        """
