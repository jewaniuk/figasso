# figasso

git mode: main

python library (`import figasso`, cli `figasso`) for academic figures that mix schematics, diagrams and data plots on one canvas, with svg as the core format. successor to fatplotlib (`~/projects/fatplotlib`), which is reference only.

- design records live in `docs/design/`: `architecture.md` for decisions across layers, `<layer>.md` per layer. read the ones a task needs and update them when a decision changes
- layers are subpackages of `src/figasso/` forming a pyramid: a layer imports only from layers below it, siblings never import each other, and layout imports geometry only. run `uv run lint-imports` after changing imports
- `uv` manages the environment: `uv run`, `uv add`
- code mode switches per session; core api design is done in suggestion mode where possible
- tests only where truly useful (core behaviour, regressions), each easy to understand
