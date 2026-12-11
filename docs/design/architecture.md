# Architecture

figasso is one package for academic figures that mix schematics, diagrams, and data plots on one canvas, with SVG as the core format. It succeeds fatplotlib, which stays as reference only.

This record holds the decisions that span layers. Each layer gets its own `docs/design/<layer>.md` when it is designed. Revisit at first release.

## The pyramid

figasso is written in American English (`Color`, `color`).

Each layer is a subpackage of `figasso`. A layer imports only from layers below it, and layers on the same line are independent of each other. `lint-imports` checks this, using the contracts in `pyproject.toml`.

```
output
figure
plot | anim
text
svg | layout        (layout imports geometry only)
theme
geometry
```

- **geometry**: points, vectors, transforms and lengths
- **theme**: fonts, default widths, light and dark color sets, and color handling
- **svg**: one class per svg element
- **layout**: the grid that places panels, with space tweaked per panel
- **text**: text as glyph outlines, fonts always embedded
- **plot**: data plots
- **anim**: animation timelines
- **figure**: the canvas, placing content, panel labels, output targets
- **output**: writing files, and the `figasso` cli

## Canvas and lengths

- You draw in a y-up canvas. At build, points are mapped into y-down pt. No flip transform is written into the SVG, so text and imported SVG stay upright.
- A length is either **scaling** (canvas units, which grow with the canvas) or **fixed** (pt or em, the same size at any canvas scale). Line widths and font sizes are usually fixed, and positions usually scaling. This split must stay easy to understand.
- Lengths are written with unit constants (`2.2 * inch`, `1 * em`), never strings, and a bare number is in canvas units. Everything is pt internally. See `geometry.md`.
- figasso is numpy throughout. Any array-like is accepted as input and converted once.

## SVG

- Classes are merged: one per element, with typed fields and geometry methods (bounds, transforms) on the same class.
- There are three tiers:
  - **typed core**: the common elements and attributes, checked
  - **escape hatches**: `attrs=` on any element, a generic `Element`, and `Raw` markup
  - **import**: existing SVG files brought in as elements
- Everything is emittable as SVG. Each other output warns about what it cannot render rather than failing silently.
- Filters, blend modes, and masks are planned (jewaniuk/tasks#170).

## CSS

figasso writes CSS from Python data (theme colors as CSS variables, and animation) and never reads hand-written CSS.

## Animation

- Animation is a Python timeline model, independent of any one output.
- Outputs come in this order: CSS (for HTML slides), then frames (mp4, gif). SMIL is optional, and Blender is long term (jewaniuk/tasks#171).
- SVGs carry stable, meaningful ids with a per-figure prefix, so several figures can share one page, and tokens are CSS variables.

## Tests

Tests are written only where truly useful: core behaviour, anything risky (parsers, saved data), and a regression test for each bug fixed. Each test should be easy to understand. Visual output is checked by eye, not by tests.
