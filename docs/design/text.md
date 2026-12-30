# Text

Text as glyph outlines, typeset by typst, designed in jewaniuk/tasks#165. Text sits above svg and theme, and below plot, anim and figure. Choosing and bundling more font pairings is jewaniuk/tasks#175.

## The bridge

- typst-py typesets typst markup into SVG. One `typst.Compiler` is reused, since a fresh one costs about 180 ms per call. Results are cached by markup, size in pt, fonts and preamble.
- typst's SVG is parsed into figasso nodes, not kept as markup. Each glyph becomes a `Symbol` (a def) placed with `Use`, and rules such as fraction bars become `Path`s. The defs registry writes each def once per content, so a glyph used by many labels is written once, with a stable id that has the figure's prefix.
- Glyph outlines are SVG path strings. Text reads typst's subset of them into `Path` commands: typst 0.15 writes a leading `M 0 0`, then relative `m`, `l`, `h`, `v` and `c`, and `Z`, with no quadratics. svg itself still parses no path strings.
- Color: typst writes a fixed fill into every glyph. The bridge sets a placeholder fill and strips it, so glyphs inherit the fill of their group, and rules use `currentColor`. The placeholder (`#010203`) and the baseline marker's fill (`#030201`) are near-black values no one picks on purpose. Markup that does use the placeholder gets the theme's text color, and only the first glyph in the marker's fill is taken as the marker, so a user's glyph in it is drawn as written. Other paint set in the markup (strokes, translucent colors) is kept, with alpha written as its own opacity. A glyph typst draws as an image, such as an emoji, raises an error. Theme colors, dark mode and animation then reach text like any other element.

## Metrics

Carried over from fatplotlib:

- The text box runs from the font's ascender to its descender, so every plain string at one size has the same box unless math makes it taller.
- The baseline comes from a zero-width marker glyph set before the markup, so it is exact even for tall math. The markup is set in a box after the marker, so a block equation such as `$ x $` stays on the marker's line.
- The cap height (where the tops of capitals and digits sit) comes from one extra compile per size and font, so labels can hang from their capitals.

## The `Text` node

- `Text(markup, at=(x, y), size=1 * em, ha="left", va="baseline", angle=0, fill=Colors.fg)`. `fill` is a plain color, written on the text's group as both `fill` and `color`, so glyphs and rules follow it. The glyphs are laid out in a y-up pt frame around the anchor `at`, a canvas point.
- `ha` (`left`, `center`, `right`) and `va` (`top`, `cap`, `baseline`, `bottom`) are separate keywords typed as literals, named as in matplotlib, so changing one keeps the other's default. `angle` turns the text about its anchor (`90 * deg` for a y axis label).
- Like `Use`, `transformed` moves only the anchor, so text stays upright and keeps its fixed size, and `bounds()` is the anchor point. Its size in pt comes from `extent()`, a box relative to the anchor, which layout needs for margins.
- Sizes are lengths. Typesetting needs pt, so it happens once units are known (at emit, or when layout measures), not when the node is made.

## Fonts

- The theme names fonts as family strings: `font` for text and `math_font` for math. Changing one leaves the other alone. Text turns them into typst `set` rules.
- New Computer Modern ships with figasso in sans (the default) and serif, each with its math font, under `src/figasso/fonts/newcm/`.
- System fonts are searched too. A family that is neither bundled nor installed raises an error naming it at the first typeset, rather than typst silently falling back. The error comes from typst's `unknown font family` warning. Theme cannot check this, since it sits below text.
- typst embeds its own New Computer Modern serif and math, which typst-py cannot turn off. The bundled serif copies still pin the version and give lualatex the same files.

```python
fa.Theme()                                          # newcm sans text and math
fa.Theme(font="Inter")                              # new text font, newcm sans math kept
fa.Theme(font="Fira Sans", math_font="Fira Math")   # a whole pair
```

## Preamble

- figasso's own macros are always available: `ket`, `bra`, `braket` (delimiters grow like LaTeX's `braket` package) and `ldots`. They live in a `.typ` file in text.
- `Theme(preamble=...)` holds the user's own typst, placed after the font rules and macros. It is plain data in theme, which text reads, so the pyramid holds.

## Out of scope

- compiling many labels in one typst call. The cache should be enough
- turning em into pt, which uses the target and belongs to whoever builds
- panel labels and text placed by layout, which belong to figure (jewaniuk/tasks#167)
