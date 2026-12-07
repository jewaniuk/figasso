# architecture

figasso is one package for academic figures that mix schematics, diagrams and data plots on one canvas, with svg as the core format. it succeeds fatplotlib, which stays reference only.

this record holds the decisions that span layers. each layer gets its own `docs/design/<layer>.md` when it is designed. revisit at first release.

## the pyramid

each layer is a subpackage of `figasso`. a layer imports only from layers below it, and layers on the same line are independent of each other. `lint-imports` checks this (contracts in `pyproject.toml`).

```
output
figure
plot | anim
text
svg | layout        (layout imports geometry only)
geometry | theme
```

- **geometry**: points, vectors, transforms and lengths
- **theme**: design tokens (colours, strokes, fonts)
- **svg**: one class per svg element
- **layout**: the grid that places panels, with space tweaked per panel
- **text**: text as glyph outlines, fonts always embedded
- **plot**: data plots
- **anim**: animation timelines
- **figure**: the canvas, placing content, panel labels, output targets
- **output**: writing files, and the `figasso` cli

## canvas and lengths

- you draw in a y-up canvas. at build, points are mapped into y-down pt; no flip transform is written into the svg, so text and imported svg stay upright
- a length is either **scaling** (canvas units, grows with the canvas) or **fixed** (pt or em, the same size at any canvas scale). line widths and font sizes are usually fixed, positions usually scaling. this split must stay easy to understand

## svg

- merged classes: one per element, with typed fields and geometry methods (bounds, transforms) on the same class
- three tiers:
  - typed core: the common elements and attributes, checked
  - escape hatches: `attrs=` on any element, a generic `Element`, and `Raw` markup
  - import: existing svg files brought in as elements
- everything is emittable as svg. each other output warns on what it can't render rather than failing silently
- filters, blend modes and masks are planned (jewaniuk/tasks#170)

## css

figasso writes css from python data (theme tokens as css variables, animation) and never reads hand-written css.

## animation

- a python timeline model, independent of any one output
- outputs in order: css (for html slides), then frames (mp4, gif). smil is optional, blender is long term (jewaniuk/tasks#171)
- svgs carry stable, meaningful ids with a per-figure prefix, so several figures can share one page, and tokens are css variables

## tests

only where truly useful: core behaviour, anything risky (parsers, saved data), and a regression test per bug fixed. each test should be easy to understand. visual output is checked by eye, not by tests.
