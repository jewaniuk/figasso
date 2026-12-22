# Geometry

Points, transforms, boxes and lengths, designed in jewaniuk/tasks#163. Geometry is the bottom of the pyramid and imports no other layer.

## Units

figasso works in pt (1/72 in) internally, as PDF, SVG and Typst do. Each unit has its job:

- **pt**: font sizes and line widths
- **em**: spacing that should grow with the text (gaps, padding, label offsets). 1em is the base font size set by `Target`, so a larger base for a talk grows every em gap with it
- **inch, cm, mm**: physical sizes, such as a figure's width. They become pt as soon as they are written
- **canvas units**: the coordinates you draw in. Their size in pt is known only once layout has sized the panel

LaTeX's `pt` is 1/72.27 in, slightly smaller than figasso's, so widths taken from LaTeX are best given in `inch`.

## Lengths

A length is written with unit constants, imported from `figasso.units` (`pt`, `em`, `inch`, `cm`, `mm`). A bare number is in canvas units:

```python
from figasso.units import em, inch, pt

width = 2.2 * inch
offset = 2 * pt + 0.5 * em
x = 3.0  # canvas units
```

- There are no length strings such as `"2.2in"`: constants are type checked, autocompleted and support arithmetic.
- One `Length` class holds three parts: pt, em and canvas units. Physical units are stored as pt. Sums of mixed units stay exact, as in Typst.
- A length is **fixed** when its canvas part is zero, and **scaling** otherwise. This is derived from the value, never stored as a flag.
- Adding a bare number to a length is an error, since the number's unit is ambiguous. `0` is allowed, so `sum()` works.
- Lengths cannot be compared (`1 * em < 5 * pt` has no answer before build).
- A length becomes pt at build: `length.to_pt(units)`, where `Units(canvas=..., em=...)` holds pt per canvas unit and pt per em. figure fills `Units` from `Target` and the solved layout, so geometry never imports either.

## Points

- There is no `Point` or `Vector` class. Points are numpy arrays in canvas units: a tuple `(x, y)`, a `(2,)` array or an `(N, 2)` array is accepted wherever points go, and one helper turns any of them into an `(N, 2)` float array.
- Arrays hold canvas units only. Anything fixed (a label 2 pt off a point, a 3 pt tick) is a `Length` field on the element, never inside the array.
- Helpers on arrays (distance, angle, unit vector) are added when something needs them.

## Transforms

- One `Affine` class covers every transform: translate, rotate, scale, skew, reflection and any composition. It holds the six numbers of SVG's `matrix(a b c d e f)`. Anything beyond affine cannot be written in SVG, so no other transform types are planned.
- `Affine` is immutable, and composing two is one small matrix product.
- `affine.points(p)` maps points and `affine.vectors(v)` maps directions and offsets, which skip the translation. Each runs one vectorized product over an `(N, 2)` array, never a loop.
- `Affine.flip_y(height)` maps a y-up box of that height to y-down, for writing escape-hatch SVG from y-up data (see `svg.md`).
- `Affine` writes no SVG itself. svg writes `matrix(a b c d e f)` from its six numbers, with the shared number formatter that rounds everything it writes.

## Angles

Angles are plain floats in radians, as in `math` and numpy. `deg` (π/180) is imported from `figasso.units` alongside the lengths, so `Affine.rotate(30 * deg)` and `Affine.rotate(np.pi / 6)` are the same. A bare `rotate(30)` means 30 radians, which users coming from SVG or matplotlib have to learn. Rotations are counterclockwise in the y-up canvas.

## Boxes

`Box` (x0, y0, x1, y1) serves layout's inner and outer boxes and svg's bounds, with union, containment and named anchors (`"top left"`, `"top"`, `"center"`). Boxes are always y-up, so top is the larger y: everything stays y-up until the final map to the page.

## Paths

Built in svg (jewaniuk/tasks#164), decided here: a path is an `(N, 2)` array of vertices plus an array with one command per vertex (move, line, cubic, close), so transforming it is one product. Quadratics are stored as the equal cubic. SVG arcs are converted to cubics when the path is made, since arcs do not survive an affine cleanly; the error is far below visible. Circles and ellipses stay exact as their own elements.

## Canvas to page

You draw in a y-up canvas. Each panel's map from canvas to page is one `Affine` (scale, flip y, then translate into its layout box), composed by figure and applied to points as they are written. Imported SVG, already y-down, is placed with an affine that does not flip. No flip transform is written into the SVG.

## Arrays

figasso is numpy throughout. Public functions take any array-like and convert it once with `np.asarray`, so JAX arrays and CPU PyTorch tensors work as input (a tensor tracking gradients needs `.detach()` first). Computing inside the caller's array library (the Python array API standard) is not planned, because the output is SVG text.
