# new computer modern

the bundled font sets: text and math in the computer modern design, in sans (the default) and serif.

sans, families `New Computer Modern Sans` and `New Computer Modern Sans Math`:

- `NewCMSans10-{Regular,Bold,Oblique,BoldOblique}.otf`: text
- `NewCMSansMath-Regular.otf`: math

serif, families `New Computer Modern` and `New Computer Modern Math`:

- `NewCM10-{Regular,Bold,Italic,BoldItalic}.otf`: text
- `NewCMMath-Regular.otf`: math

the math fonts are opentype fonts with a MATH table, so they work in typst and in lualatex with `unicode-math`.

copied unmodified from the `newcomputermodern` package in texlive 2026 (`texlive-fontsextra 2026.1`, `/usr/share/texmf-dist/fonts/opentype/public/newcomputermodern/`). released under the GUST Font License (`GUST-FONT-LICENSE.txt`), which is the latex project public license 1.3c with a request to rename modified fonts.

to match the sans fonts in a lualatex paper:

```latex
\usepackage{unicode-math}
\setsansfont{NewCMSans10-Regular.otf}[
  BoldFont=NewCMSans10-Bold.otf,
  ItalicFont=NewCMSans10-Oblique.otf,
  BoldItalicFont=NewCMSans10-BoldOblique.otf]
\renewcommand{\familydefault}{\sfdefault}
\setmathfont{NewCMSansMath-Regular.otf}
```

to match the serif fonts:

```latex
\usepackage{unicode-math}
\setmainfont{NewCM10-Regular.otf}[
  BoldFont=NewCM10-Bold.otf,
  ItalicFont=NewCM10-Italic.otf,
  BoldItalicFont=NewCM10-BoldItalic.otf]
\setmathfont{NewCMMath-Regular.otf}
```
