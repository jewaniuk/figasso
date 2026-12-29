# Theme

The house style and color handling, designed in jewaniuk/tasks#163. Theme sits above geometry, whose lengths it uses for widths and sizes, and below svg and layout.

## What fatplotlib got wrong

fatplotlib put colors, opacities and line widths behind one `Token("name")` type with string names, and every paint field took a literal, a token or a mix. Names had no autocomplete, typos surfaced at build, and widths were tokens even though they must not change between themes. figasso separates these.

## One theme, two color sets

- A `Theme` is a house style: font families, default sizes in em (`Target` sets what 1em is), default line widths, and colors. Fonts are named here and typeset by text (see `text.md`).
- Fonts and widths are defined once, so a figure's geometry is identical in both color sets.
- Colors come as a **light** and a **dark** set inside the theme, not two themes. Nothing ties a set to an output: papers, slides or anything else may use either.
- Default widths are what plots fall back on (axis lines, ticks). Anything drawn by hand takes a number, such as `width=0.6 * pt`. There are no named width constants.
- `Theme(colors=..., font=..., math_font=..., preamble=..., sizes=Sizes(...), widths=Widths(...))`, all keyword-only with defaults, so `Theme()` works and overriding one size keeps the rest. `colors` is the `Colors` subclass itself and `font` and `math_font` family names (default `"New Computer Modern Sans"` and `"New Computer Modern Sans Math"`), and `preamble` the user's own typst (default empty). `Sizes` (in em): `label`, `tick`, `legend`, `panel`. `Widths` (in pt): `axis`, `tick`, `grid`, `line`. Every field is a `Length`. The lists grow with the plot port (tick length, panel label weight).

## Colors

A project declares its own color names in a subclass of `fa.Colors`, each with its light value and, if it differs, its dark value:

```python
class Colors(fa.Colors):  # the base defines fg, bg, grid and muted
    pump = fa.Color("#e89145")  # the same in light and dark
    signal = fa.Color("#6ce4bd", dark="#5fd3c6")
    bg = fa.Color("#ffffff", dark="#1e1e1e")  # overrides a base color


theme = fa.Theme(colors=Colors, font="Inter", sizes=fa.Sizes(tick=0.9 * em))
line = Line(xs, ys, stroke=Colors.pump)
glow = fa.Mix(Colors.signal, Colors.bg, 0.7)
```

- Each name is written once, with its values. A dark value falls back to light, so no name can be missing from a set.
- When the class is defined, each attribute becomes a named reference. `Colors.pump` resolves per color set at build, and is `var(--pump)` (with the figure's id prefix) in CSS output. Editors still see a `Color`, so names are autocompleted and typos fail in the editor.
- figasso names only the colors its own plots need. Users override them like any other name.
- A literal color value is accepted wherever a color goes, and is the same in both sets. It is a hex string (`"#ff0000"` or `"#ff000080"`) or 3 or 4 channels in any array-like: integers run from 0 to 255, as in 8-bit images, and floats from 0 to 1, as in matplotlib. One float makes every channel 0 to 1, so `(1.0, 0, 0)` is red and `(1, 0, 0)` nearly black. A channel out of range raises rather than being clipped. Short hex (`"#f00"`) and css color names (`"red"`) are not accepted.
- `Colors` names each color first defined in it or a subclass (`__init_subclass__`), so no metaclass is needed and type checkers see a plain `Color`. A color reused elsewhere (an alias, a dataclass default) keeps its first name, and a color in any other class stays a literal. `Colors.resolve(color, color_set)` looks a named color up by name on the theme's subclass, so an override reaches every use of the base name, figasso's own plots included. A name missing from the theme's subclass raises: every named color belongs there, and anything else is a literal value.

## Sharing a theme

A multi-figure project keeps its `Colors` class and `Theme` in one module (`theme.py`) that every figure imports. This needs no code in figasso, only a tutorial page in the docs. There is no TOML theme file: names defined outside Python would lose autocomplete and typo checks.

## Color handling

Color handling lives in theme for now, in its own module, and may later become a layer of its own.

- `Color`: RGBA as numpy floats, read from any color value and written out as hex, floats 0 to 1 or integers 0 to 255 (`to_hex`, `to_rgba`, `to_rgba255`), with an optional dark value and the name set by `Colors`
- oklab, the perceptual space colors blend in by default, and `Mix`, a blend of two colors that may be named, resolved per color set
- the color half of colormaps: stops and sampled colors, which may be named. The data half (norms, scales) belongs to plot

## Out of scope

`Themed` (different content per color set) is left out. Colormaps that take named colors should cover its main use. If it is needed, it belongs to figure.
