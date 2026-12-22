# SVG

One class per SVG element, designed in jewaniuk/tasks#164. svg sits above geometry and theme, beside layout.

## Elements

- Elements are `@dataclass(slots=True, kw_only=True)` classes, mutable so a figure can be drawn and then tweaked. The heavy data (vertices) lives in numpy arrays and is formatted in one vectorized pass, never one Python object per point.
- Each element has a small fixed set of methods: `bounds()`, `transformed(affine)` (returns a copy) and `emit(ctx)`. User code composes figures with functions that return elements, as gdsfactory cells do. That is a docs pattern, not a separate API.
- The typed core covers `g`, `path`, `rect`, `circle`, `ellipse`, `line`, `image`, linear and radial gradients and patterns (as paint values), `clipPath` (as `Group(clip=)`), `use`, `symbol` and `a` (`Link`). `polyline` and `polygon` are `Path` methods.
- `title` and `desc` are fields on every element, written as its first children, rather than classes of their own.
- Children paint in list order, first at the back, so list order is the z-order. A `zorder` across a whole figure belongs to figure (jewaniuk/tasks#167).
- `Node.emit` calls each class's `_emit`, then adds what every element may carry: id, title and description.
- `<text>` is left to the escape hatches: its bounds need font metrics, and figasso's text is glyph outlines (text layer). `foreignObject`, `switch` and `view` are escape hatches too. SMIL `<animate*>` belongs to anim, and filters, blend modes and masks to jewaniuk/tasks#170.
- `Symbol(children=..., unit=1 * pt)` draws its children in a y-up frame whose unit is `unit` (`1 * em` grows with the text), and `Use(symbol=..., at=(x, y))` places it at a canvas point. `Use.transformed` moves only the point, so the symbol keeps its size and orientation, and its bounds are that point. Scatter markers and text glyphs both use this. The def is written as a `<g>`, since `<symbol>` brings a viewport some renderers clip to.
- Gradients (`LinearGradient`, `RadialGradient`) and `Pattern` are paint values in canvas units, so they line up across elements. Gradient `stops` take any sequence of `(offset, color)` pairs, so one list, or later a theme colormap (jewaniuk/figasso#5), serves many gradients. On an element with its own transform they get a `gradientTransform` or `patternTransform` that undoes it.
- `Group(clip=<any element>)` clips the children, under the group's transform. A clipped group's bounds are cut to the clip's, and are `None` if the clip misses every child.
- Defs are written once per content, with ids from a hash of it.
- `marker` is left out of the typed core: markers render differently across renderers and their bounds are invisible, so figasso draws arrows as geometry, and `Use` covers point markers. `Verbatim(defs=[Element("marker", ...)])` and `attrs={"marker-end": ...}` reach it.

## Paths

A path is an `(N, 2)` vertex array plus a command array with one code per vertex (see `geometry.md`): move, line, cubic (each of its three points) and close (holding a copy of the subpath's start). Bounds, length and the path data then run on arrays, with no loop per point. A path is drawn with one builder whose calls mix freely, since the pen always knows its point and heading. Each call adds to the path and returns it, so style is set where the path is made:

```python
p = (
    Path(stroke=Stroke(paint=Colors.fg, width=0.6 * pt))
    .move_to(0, 0)  # starts a subpath
    .line_to(2, 0)  # absolute
    .line_by(0, 1)  # relative to the pen
    .arc(0.5, 90 * deg)  # tangent to the heading, turning left
    .forward(1)  # along the current heading
    .cubic_to((1, 3), (0, 3), (0, 2))
    .cubic_by((0, -1), (1, -1), (1, 0))  # every point relative to the pen
    .close()
)
p = Path(fill=Colors.muted).polygon(points, radius=0.2)  # rounded corners
p = Path(stroke=s).polyline(points)
p = Path(vertices=vertices, commands=commands)  # raw arrays
```

- `_to` is absolute and `_by` relative. Heading calls (`forward`, `turn`, `arc`) follow the pen's direction.
- `polyline` and `polygon` add a subpath, so several can share one path.
- A path's fill is none by default, since most paths are open lines. Other shapes fill with `fg`.
- Quadratics are stored as the cubic that draws the same curve, and arcs become cubics of at most 90° each.
- Arc and corner radii are canvas units, since the builder runs before layout knows the size of a pt.
- `length()` gives the length along the path, and `point_at(t)` the point and the tangent's angle in radians at a fraction along it (arrowheads, labels on wires, motion in anim).
- SVG path strings are not parsed. `trim` and `split` wait for arrows.

## Emitting

`element.emit(ctx)` returns an `xml.etree.ElementTree` element. ElementTree escapes everything it writes. `Emit` carries the canvas-to-page `Affine`, `Units`, the theme and color set, whether named colors are written as `var(--prefix-name)` or hex, the per-figure id prefix, and the defs registry (gradients, clips, patterns, symbols), which writes each def once. An `Svg` root holds width, height, viewBox (pt) and `<defs>`. Users only meet `emit` when they write their own element.

Numbers are absolute and rounded to 0.01 pt by default, set on the context.

With CSS variables on, a named color is written as `var(--prefix-name)` in the `style` attribute, since not every browser reads `var()` in a presentation attribute, and a mix of one as `color-mix`. svg does not define the variables: output writes them once per HTML page, with its light and dark switch. A standalone SVG file always gets color values, since nothing would define them.

## Transforms

- `Group(transform=A)` is baked: children's points are multiplied through, so bounds stay exact and fixed stroke widths are untouched.
- `Group(transform=A, live=True)` writes `transform="matrix(...)"` with the page-space matrix `M·A·M⁻¹` (`M` the canvas-to-page map), so it still acts y-up. anim needs live groups. A CSS `transform` replaces the attribute rather than composing with it, so animated groups will likely wrap an inner `<g>`. A live group scales strokes, as any SVG transform does, and `transformed` composes onto its transform like any other.
- Shapes keep their geometry and gather transforms in their own `transform`, applied before the page map. When the result only scales and flips, a rect, circle, ellipse or image is written in page coordinates. When it rotates or skews, the element writes its own `transform` with `vector-effect="non-scaling-stroke"`, so it stays exact. Its coordinates are scaled to pt first, and the matrix's rotation entries keep 6 decimals.
- A circle that a transform stretches is written as an `<ellipse>`. An image stays upright on the page unless its transform mirrors it.
- A path's vertices go through its transform and the page map when written, so paths never need an element transform.

## Bounds

`bounds()` is the geometric `Box` in canvas units, exact at cubic extrema, without stroke width.

## Escape hatches

- `attrs=` on any element is written as given on its outermost tag and overrides typed fields, including a CSS-variable color in `style`. Its coordinates are page pt, not mapped.
- `Element(tag, attrs, children)` is a plain SVG tree, and `Element.parse(markup)` reads one from markup. Children are elements or text, so mixed text like `<text>a<tspan>b</tspan>c</text>` survives. An `Element` never draws on its own.
- `Verbatim(content=[...], at=, size=, view=)` places elements on the canvas: the content is y-down in its own units, and its `view` box (default `(0, 0, *size)`) is stretched to fill `size` canvas units with its bottom-left corner at `at`, through a positioning `<g>`. The box is its bounds.
- `Verbatim(defs=[...])` adds hand-written defs (markers, gradients) to the figure's defs, once each, keeping their ids. One with only defs draws nothing, so its bounds are `None`. `bounds()` is `None` for anything that draws nothing, and groups skip it.
- Ids in `Element`s and `attrs=`, and every `url(#…)` and `href="#…"` reference in them, get the figure's prefix when written, like `Node.id`. So `Verbatim(defs=[Element("marker", {"id": "arrow"}, ...)])` plus `attrs={"marker-end": "url(#arrow)"}` reaches markers.
- `Affine.flip_y(height)` turns y-up points into the y-down coordinates of such a box, so escape hatches can be written from y-up data. A flip transform on the wrapper is not offered, since it would turn text upside down.

## Import

`Verbatim.read(path, at=, width= or height=)` reads an SVG file with ElementTree into a `Verbatim` of `Element`s, kept simple until a use case needs more.

- The viewBox (or a px width and height) is the `view`, and the missing one of width and height follows its aspect ratio.
- The root `<svg>` becomes a `<g>` that keeps its paint and style attributes, since its children inherit them.
- `metadata` and anything in an editor's own namespace (inkscape, sodipodi) are dropped. `xlink:href` becomes `href`, and `xml:space` is kept. `Element.parse` does the same.
- Ids and references get the figure's prefix when written, as for any `Element`, since the import cannot know the prefix. The file's own `<defs>` stay in the content.
- `find(id)` on a `Verbatim` or `Element` returns the element with that id, to restyle it.
- `<style>` blocks are kept with a warning, since figasso does not scope hand-written CSS.
