"""Typed SVG element classes with geometry methods, escape hatches, and SVG import."""

from figasso.svg.emit import Emit
from figasso.svg.group import Group, Link
from figasso.svg.node import Node
from figasso.svg.paint import ColorStop, LinearGradient, Paint, Pattern, RadialGradient, Stroke
from figasso.svg.path import Command, Path
from figasso.svg.root import Svg
from figasso.svg.shapes import Circle, Ellipse, Image, Line, Rect, Shape
from figasso.svg.symbols import Symbol, Use
from figasso.svg.verbatim import Element, Verbatim

__all__ = [
    "Circle",
    "ColorStop",
    "Command",
    "Element",
    "Ellipse",
    "Emit",
    "Group",
    "Image",
    "Line",
    "LinearGradient",
    "Link",
    "Node",
    "Paint",
    "Path",
    "Pattern",
    "RadialGradient",
    "Rect",
    "Shape",
    "Stroke",
    "Svg",
    "Symbol",
    "Use",
    "Verbatim",
]
