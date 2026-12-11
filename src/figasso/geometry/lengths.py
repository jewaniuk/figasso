"""Lengths in pt, em and canvas units, and the unit constants they are written with."""

from dataclasses import dataclass
from numbers import Real


@dataclass(frozen=True, slots=True)
class Units:
    """The size of each relative unit in pt, known once the target and layout are set.

    Attributes:
        canvas: pt per canvas unit
        em: pt per em
    """

    canvas: float
    em: float


@dataclass(frozen=True, slots=True)
class Length:
    """A length made of pt, em, and canvas parts, kept apart until build.

    Physical units are stored as pt. Lengths add and subtract with each other and scale by numbers. Adding a bare
    number raises, since its unit is ambiguous, except `0` so that `sum()` works. Lengths cannot be ordered, since
    `1 * em < 5 * pt` has no answer before build.

    Attributes:
        pt: part in pt
        em: part in em
        canvas: part in canvas units
    """

    pt: float = 0.0
    em: float = 0.0
    canvas: float = 0.0

    __array_ufunc__ = None  # makes numpy scalars defer to `__rmul__`, so `np.float64(2) * pt` is a length

    @property
    def fixed(self) -> bool:
        """Whether the length keeps its size at any canvas scale, which holds when its canvas part is zero."""
        return self.canvas == 0

    def to_pt(self, units: Units) -> float:
        """Convert the length to pt.

        Args:
            units: size of each relative unit in pt

        Returns:
            length in pt
        """
        return self.pt + self.em * units.em + self.canvas * units.canvas

    def __add__(self, other: Length | float) -> Length:
        if isinstance(other, Length):
            return Length(self.pt + other.pt, self.em + other.em, self.canvas + other.canvas)
        if isinstance(other, Real) and other == 0:  # lets `sum()` start from 0
            return self
        raise TypeError(f"cannot add {other!r} to a length; give it a unit, such as `{other!r} * pt`")

    __radd__ = __add__

    def __sub__(self, other: Length | float) -> Length:
        return self + -other

    def __rsub__(self, other: Length | float) -> Length:
        return -self + other

    def __neg__(self) -> Length:
        return self * -1

    def __mul__(self, other: float) -> Length:
        if not isinstance(other, Real):  # `pt * em` has no meaning
            return NotImplemented
        return Length(self.pt * other, self.em * other, self.canvas * other)

    __rmul__ = __mul__

    def __truediv__(self, other: float) -> Length:
        if not isinstance(other, Real):
            return NotImplemented
        return Length(self.pt / other, self.em / other, self.canvas / other)


pt = Length(pt=1.0)  # 1/72 in, as in pdf, svg and typst
em = Length(em=1.0)  # the base font size set by the target
inch = Length(pt=72.0)
cm = inch / 2.54
mm = cm / 10.0
