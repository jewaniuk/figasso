# Layout

The user-facing layout API, designed in jewaniuk/tasks#162 against the tree-generator and growing reference figures from fatplotlib. These two cover most figures. Edge cases (protocol-desc's dividers between rows, text that refers to panel letters) are left for when a figure needs them.

This record is **provisional**. It is accepted once growing and tree-generator have been built in figasso and the API has been reviewed against them.

## The figure is a grid

Every figure is one flat grid, and the figure object is that grid. You picture the lines that separate the parts of the figure, then fill the cells by slicing:

```python
fig = fa.Figure(rows=3, cols=2, width="columnwidth", height=3.8 * inch, heights=(2, 3, 3))
fig[0, 0] = fid
fig[1, 0] = rate
fig[2, 0] = sweep
fig[0:2, 1] = key
fig[2, 1] = bar
```

- Any arrangement that tiles with rectangles fits one flat grid, once every dividing line is extended across the figure. Grids are not nested, until a figure really needs it.
- Parts that do not fit the grid are overlays, a semi-escape hatch (see below).
- The debug view (`g` in the preview, or `debug=True` when saving) draws the track lines, shades the gaps, dashes each outer box and names each cell.

## Inner and outer boxes

Every item has an **inner box** (what aligns: a plot's rectangle, a colorbar's strip, a drawing's box) and an **outer box** (the inner box plus its decorations: tick labels, axis labels). A drawing has no decorations, so its two boxes are the same.

- Grid lines are inner edges: every item's inner box lies on the edges of the tracks it spans. Plots in one column share their spines, and a colorbar beside a plot shares its top and bottom, with no alignment option.
- Margins (outer minus inner) are measured from the placed item. A column's label strip is the widest margin in it, so long labels never squash a plot. The solve repeats until the margins settle, because they depend on the size (the number of ticks, a drawing's fixed-size text).

## Track sizes

Lengths are unit constants, never strings (see `geometry.md`). Keywords such as `"auto"`, `"textwidth"` and `"columnwidth"` stay strings, typed as literals.

`heights` and `widths` give one entry per track. Each entry sizes the track's **inner** extent, so equal entries mean equal data areas whatever labels hang off them. An entry is one of three things:

- a number: a share of the leftover space
- a length such as `2.2 * inch` or `1 * em`: fixed
- `"auto"`, the default: the size its content asks for (a drawing's aspect, a legend's or colorbar's natural size). A track whose content asks for nothing (only plots) takes an equal share of the leftover space, as CSS `auto` tracks do

The figure's `width` comes from the target (`"textwidth"`, `"columnwidth"`) or a length. Its `height` is solved when aspects determine it. Otherwise it is required, with an error that says so. Conflicting constraints raise an error naming them; a share is never silently ignored.

## Gaps

`row_gap` and `col_gap` (default `1 * em`) set the space between the inner boxes of neighbouring tracks. A tuple sets each line on its own, e.g. `row_gap=(0.5 * em, 1 * em)`. Outer boxes also keep a minimum clearance, so decorations push neighbours further apart only where they would collide.

## Items

Layout options are keywords on the content, next to `label`:

- `align`: where an item smaller than its slot sits, e.g. `"left"` or `"center left"` (CSS's `align-self`)
- `aspect`: a fixed width / height of the inner box
- `label`: `False` skips the panel label, a string replaces the letter

Fixed sizes that belong to one item stay on it, e.g. a colorbar's `thickness=1 * em`.

## Relations across tracks

`fig.same_height(e, f)` and `fig.same_width(...)` make the inner boxes of items in different tracks equal. Tree-generator needs this: e spans row 0 and f spans rows 1-2, so track sizes cannot say it.

## Overlays

`fig.overlay(b, on=a, at="top right")` places an item over another without taking grid space.

- An overlay on a drawing takes that drawing's scale.
- An overlay on a plot (an inset) is placed in data or axes coordinates, never in hand-tuned fractions.

## Anchors and connectors

Elements keep their identity after layout, so content is drawn eagerly, with no draw callbacks. Any element gives anchors, and `fig.connect(h_box.anchor("bottom left"), c_box.anchor("top left"))` draws a leader line once positions are solved.

## Panel labels

- Labels never take space, and the paper and talk versions of a figure have identical geometry. `Target` turns labels on or off.
- Plots and drawings are labelled by default; legends, colorbars and other overlays are not.
- Letters follow the grid: `labels="rows"` (default) sorts items by first row then first column, and `labels="columns"` by first column then first row. A labelled overlay takes the letter after the item it sits on. `fig.label_order(...)` lists the order in full when neither fits.
- Each label sits at the top-left of its item's outer box. Labels of items starting in the same row share the highest top, and those starting in the same column share the leftmost left edge. Overlay labels are not aligned.

## Targets

`Target` carries over from fatplotlib unchanged: text width, column width, base font size (what em lengths scale) and whether labels are drawn. One script re-solves for a paper or a talk.

## Split across layers

- **layout** imports geometry only. It solves a grid of abstract boxes: spans, track sizes, gaps, clearance, aspects, measured margins, equal-size relations and overlays. The solver is kiwisolver (Cassowary), as in fatplotlib.
- **figure** holds the user-facing `Figure` grid, turns plots and drawings into boxes for layout, and draws panel labels, connectors and the debug view.

## Examples

growing: widths are left out, because column 0 holds only plots (leftover space) and column 1 a legend and a colorbar (natural sizes).

```python
key = fa.Legend(entries, align="left")
bar = fa.Colorbar(cmap, norm, thickness=1 * em, label="Generation Rate [Hz]")

fig = fa.Figure(rows=3, cols=2, width="columnwidth", height=3.8 * inch, heights=(2, 3, 3))
fig[0, 0] = fid
fig[1, 0] = rate
fig[2, 0] = sweep
fig[0:2, 1] = key
fig[2, 1] = bar
```

tree-generator: a's aspect ties columns 0-1 to rows 0-1, c's and d's tie them to row 2, `same_height` splits rows 0-1 between e and f, the fixed height sets the scale, and column 2 takes the leftover width.

```
col:   0   1   2
row 0  a   a   e
row 1  a   a   f
row 2  c   d   f
```

```python
fig = fa.Figure(rows=3, cols=3, width="textwidth", height=3 * inch, labels="columns")
fig[0:2, 0:2] = a
fig[2, 0] = c
fig[2, 1] = d
fig[0, 2] = e
fig[1:3, 2] = f

fig.overlay(b, on=a, at="top right")
fig.same_height(e, f)
fig.connect(h_box.anchor("bottom left"), c_box.anchor("top left"))
fig.connect(h_box.anchor("bottom right"), c_box.anchor("top right"))
```

## Deferred

- nested grids
- filling a grid from a picture string (`"a key / b key / c bar"`)
- dividers between rows, and text that refers to panel letters (protocol-desc)
- making inner-box track sizes less surprising on the client side, if they become a problem
