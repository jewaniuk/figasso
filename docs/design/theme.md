# Theme

Design tokens and colour, designed in jewaniuk/tasks#163. Theme sits at the bottom of the pyramid, beside geometry, and imports neither it nor any other layer.

## What fatplotlib got wrong

fatplotlib put colours, opacities and line widths behind one `Token("name")` type with string names, and every paint field took a literal, a token or a mix. Names had no autocomplete, typos surfaced at build, and widths were tokens even though they must not change between themes. figasso separates these.

## One theme, two colour sets

- A `Theme` is a house style: font families, default sizes in em (`Target` sets what 1em is), default line widths, and colours.
- Fonts and widths are defined once per theme, so a figure's geometry is identical in every colour set.
- Colours come as a **light** and a **dark** set inside the theme. They are not two themes. Nothing ties a set to an output: papers, slides or anything else may use either.
- Default widths are what plots fall back on (axis lines, ticks). Anything drawn by hand takes a number, such as `width=0.6 * pt`. There are no named width constants.

## Colour names

- figasso names only the colours its own plots need (such as foreground, background and grid).
- Users declare their own colour names (`pump`, `signal`, `cavity`), once per theme, and set each in both sets.
- Figures refer to colours through typed attributes, so typos fail in the editor. A colour missing from either set is an error when the theme is defined.
- The exact API is designed in suggestion mode.

## Colour

Colour lives in theme for now, in its own module, and may later become a layer of its own.

- a colour type: RGBA as numpy floats, parsed from hex strings (`"#e89145"`) and written back to hex
- oklab, the perceptual space colours blend in by default, and `Mix`, a blend of two colours that may be theme colours, resolved per colour set
- the colour half of colormaps: stops and sampled colours, which may be theme colours. The data half (norms, scales) belongs to plot

## Out of scope

`Themed` (different content per colour set) is left out. Colormaps that take theme colours should cover its main use. If it is needed, it belongs to figure.
