# Geometry

Points, vectors, transforms and lengths, designed in jewaniuk/tasks#163. Geometry sits at the bottom of the pyramid and imports no other layer.

## Units

figasso works in pt (1/72 in) internally, as PDF and SVG output do. Each unit has its job:

- **pt**: font sizes and line widths
- **em**: spacing that should grow with the text (gaps, padding, label offsets). 1em is the base font size set by `Target`, so a larger base for a talk grows every em gap with it
- **in, cm, mm**: physical sizes, such as a figure's width. They become pt as soon as they are written
- **canvas units**: the coordinates you draw in. Their size in pt is known only once layout has sized the panel

## Lengths

A length is written with unit constants, and a bare number is in canvas units:

```python
width = 2.2 * inch
gap = 1 * em
offset = 2 * pt + 0.5 * em
x = 3.0  # canvas units
```

- There are no length strings such as `"2.2in"`: constants are type checked, autocompleted and support arithmetic.
- One `Length` class holds three parts: pt, em and canvas units. Physical units are stored as pt. Sums of mixed units stay exact, as in Typst.
- A length is **fixed** when its canvas part is zero, and **scaling** otherwise. This is derived from the value, never stored as a flag.
- A length becomes pt at build, through a context holding pt per canvas unit and pt per em: `pt + em * em_size + canvas * scale`. figure fills the context from `Target` and the solved layout, so geometry never imports either.

## Transforms

- One `Affine` class covers every transform: translate, rotate, scale, skew, reflection and any composition. It holds the six numbers of SVG's `matrix(a b c d e f)`. Anything beyond affine cannot be written in SVG, so no other transform types are planned.
- `Affine` is immutable, and composing two is one small matrix product.
- Applying a transform to points takes a numpy `(N, 2)` array and runs one vectorized product, never a loop over point objects.

## Canvas to page

You draw in a y-up canvas. Each panel's map from canvas to page is one `Affine` (scale, flip y, then translate into its layout box), composed by figure and applied to points as they are written. Imported SVG, already y-down, is placed with an affine that does not flip. No flip transform is written into the SVG.

## Arrays

figasso is numpy throughout. Public functions take any array-like and convert it once with `np.asarray`, so JAX arrays and CPU PyTorch tensors work as input (a tensor tracking gradients needs `.detach()` first). Computing inside the caller's array library (the Python array API standard) is not planned, because the output is SVG text.

## Open

- the API for single points and vectors next to `(N, 2)` arrays, and how paths store their points (settle before the svg build, jewaniuk/tasks#164)
- names of the unit constants (`in` is a Python keyword, so `inch`) and of the resolution context
