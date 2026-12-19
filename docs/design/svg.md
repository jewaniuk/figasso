# SVG

One class per SVG element, designed in jewaniuk/tasks#164. svg sits above geometry and theme, beside layout.

## Elements

- Elements are `@dataclass(slots=True, kw_only=True)` classes, mutable so a figure can be drawn and then tweaked. The heavy data (vertices) lives in numpy arrays and is formatted in one vectorized pass, never one Python object per point.
- Each element has a small fixed set of methods: `bounds()`, `transformed(affine)` (returns a copy) and `emit(ctx)`. User code composes figures with functions that return elements, as gdsfactory cells do. That is a docs pattern, not a separate API.
- The typed core covers `g`, `path`, `rect`, `circle`, `ellipse`, `line`, `image`, linear and radial gradients (as paint values), `clipPath`, `pattern`, `use`, `symbol`, `marker`, `a`, `title` and `desc`. `polyline` and `polygon` are `Path` constructors.
- `<text>` is left to the escape hatches: its bounds need font metrics, and figasso's text is glyph outlines (text layer). `foreignObject`, `switch` and `view` are escape hatches too. SMIL `<animate*>` belongs to anim, and filters, blend modes and masks to jewaniuk/tasks#170.
- `symbol` content is drawn in fixed lengths (pt, em), and `Use(symbol, at=(x, y))` places it at a canvas point. Scatter markers and text glyphs both use this.
- `marker` is a plain wrapper. figasso's own arrows are drawn as geometry, since markers render differently across renderers and their bounds are invisible.

## Paths

A path is an `(N, 2)` vertex array plus a command array (see `geometry.md`). It is drawn with one builder whose calls mix freely, since the pen always knows its point and heading:

```python
p = (
    Path.start(0, 0)
    .line_to(2, 0)                       # absolute
    .line_by(0, 1)                       # relative to the pen
    .arc(radius=0.5, angle=90 * deg)     # tangent to the last segment, turning left
    .forward(1)                          # along the current heading
    .cubic_to((1, 3), (0, 3), (0, 2))
    .cubic_by((0, -1), (1, -1), (1, 0))  # every point relative to the pen
    .close()
)
p = Path.polyline(points, radius=0.2)  # rounded corners
p = Path.polygon(points)
p = Path(vertices, commands)  # raw arrays
```

- `_to` is absolute and `_by` relative. Heading calls (`forward`, `arc`, `turn`) follow the pen's direction.
- Arcs become cubics when drawn.
- `length()` gives the length along the path, and `point_at(t)` the point and tangent at a fraction along it (arrowheads, labels on wires, motion in anim).
- SVG path strings are not parsed. `trim` and `split` wait for arrows.

## Emitting

`element.emit(ctx)` returns an `xml.etree.ElementTree` element. ElementTree escapes everything it writes. `Emit` carries the canvas-to-page `Affine`, `Units`, the theme and color set, whether named colors are written as `var(--prefix-name)` or hex, the per-figure id prefix, and the defs registry (gradients, clips, patterns, symbols), which writes each def once. An `Svg` root holds width, height, viewBox (pt) and `<defs>`. Users only meet `emit` when they write their own element.

Numbers are absolute and rounded to 0.01 pt by default, set on the context.

## Transforms

- `Group(transform=A)` is baked: children's points are multiplied through, so bounds stay exact and fixed stroke widths are untouched.
- `Group(transform=A, live=True)` writes `transform="matrix(...)"` with the page-space matrix `M·A·M⁻¹` (`M` the canvas-to-page map), so it still acts y-up. anim needs live groups. A CSS `transform` replaces the attribute rather than composing with it, so animated groups will likely wrap an inner `<g>`.
- A rect, circle or ellipse that a baked transform rotates or skews writes its own `transform` with `vector-effect="non-scaling-stroke"`, so it stays exact.

## Bounds

`bounds()` is the geometric `Box` in canvas units, exact at cubic extrema, without stroke width.

## Escape hatches

- `attrs=` on any element is written verbatim and overrides typed fields. Its coordinates are page pt, not mapped.
- `Element(tag, attrs, children)` and `Raw(markup)` are plain y-down SVG in their own coordinates, placed by a given size at a canvas point inside a positioning `<g>`. The given size is their bounds.
- `Affine.flip_y(height)` turns y-up points into the y-down coordinates of such a box, so escape hatches can be written from y-up data. A flip transform on the wrapper is not offered, since it would turn text upside down.

## Import

An SVG file is read with ElementTree into a tree of `Element`s, kept simple until a use case needs more. Width, height and viewBox give its size, metadata is dropped, and every id and reference to one (`url(#…)`, `href`) gets the figure's prefix. Children can be found by id to restyle them. `<style>` blocks are kept with a warning, since figasso does not scope hand-written CSS.
