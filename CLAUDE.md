# figasso

git mode: main

python library (`import figasso`, cli `figasso`) for academic figures that mix schematics, diagrams and data plots on one canvas, with svg as the core format. successor to fatplotlib (`~/projects/fatplotlib`), which is reference only.

- design records live in `docs/design/`: `architecture.md` for decisions across layers, `<layer>.md` per layer. read the ones a task needs and update them when a decision changes
- layers are subpackages of `src/figasso/` forming a pyramid: a layer imports only from layers below it, siblings never import each other, and layout imports geometry only. run `uv run lint-imports` after changing imports
- `uv` manages the environment: `uv run`, `uv add`
- code mode switches per session; core api design is done in suggestion mode where possible
- tests only where truly useful (core behaviour, regressions), each easy to understand

## code documentation style

follows `~/projects/eve`. google-style docstrings with explicit type hints.

- **sentences**, with capitals and full punctuation: module docstrings, and the summary line and description paragraphs of function and class docstrings
- **lowercase, no trailing period**: inline `#` comments, and the entries under `Args:`, `Returns:`, `Raises:` and `Attributes:`

```python
"""Reading a measurement's `Params` class, and loading its values from the config file."""

RANGE_KEYS = ("start", "stop", "step")  # every key of a sweep given as a range, in order


def read_declarations(params_cls: type[P]) -> Declarations[P]:
    """Read every declaration on a `Params` class, along with the value type set by each annotation.

    Args:
        params_cls: class declaring the measurement's inputs and outputs

    Returns:
        every declaration, sorted by what it declares, with each label and value type resolved
    """
    # also runs if the loop exits early through `break` or an exception
```
