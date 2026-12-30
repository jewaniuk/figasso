"""The theme a figure is built with: its colors, fonts, preamble, and default text sizes and line widths."""

from dataclasses import dataclass

from figasso.geometry import Length, em, pt
from figasso.theme.colors import Colors


@dataclass(frozen=True, slots=True, kw_only=True)
class Sizes:
    """Default text sizes, in em so they follow the base font size the target sets.

    Attributes:
        label: axis labels
        tick: tick labels
        legend: legend entries
        panel: panel labels, such as "(a)"
    """

    label: Length = 1 * em
    tick: Length = 0.8 * em
    legend: Length = 0.8 * em
    panel: Length = 1 * em


@dataclass(frozen=True, slots=True, kw_only=True)
class Widths:
    """Default line widths that plots fall back on, in pt so they match in every color set and target.

    Attributes:
        axis: axis lines
        tick: tick marks
        grid: grid lines
        line: data lines drawn without a width
    """

    axis: Length = 0.6 * pt
    tick: Length = 0.6 * pt
    grid: Length = 0.4 * pt
    line: Length = 0.8 * pt


@dataclass(frozen=True, slots=True, kw_only=True)
class Theme:
    """A house style, shared by every figure of a project.

    Fonts, sizes, and widths are defined once for both color sets, so a figure's geometry is the same in each.

    Attributes:
        colors: the project's `Colors` subclass itself, which every named color resolves through
        font: font family of text outside math
        math_font: font family of math, set separately so changing `font` keeps it
        preamble: the user's own typst, placed before every label's markup after figasso's font rules and macros
        sizes: default text sizes
        widths: default line widths
    """

    colors: type[Colors] = Colors
    font: str = "New Computer Modern Sans"
    math_font: str = "New Computer Modern Sans Math"
    preamble: str = ""
    sizes: Sizes = Sizes()
    widths: Widths = Widths()
