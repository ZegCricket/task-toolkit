# Getting started

## Installation

`task-toolkit` isn't published on PyPI yet, so install it from GitHub. With
[uv](https://docs.astral.sh/uv/):

```bash
uv add git+https://github.com/ZegCricket/task-toolkit
```

Or with pip:

```bash
pip install git+https://github.com/ZegCricket/task-toolkit
```

The package is imported as `tt`. It requires Python 3.11 or newer.

## A first example

A task usually has a configuration file that the experimenter edits and the
task reads. With `task-toolkit`, the configuration is a pydantic model that is
validated when it's loaded:

```python
from pathlib import Path
from typing import Annotated

from pydantic import BaseModel

from tt.io import load_model, save_model
from tt.types import PathWithExtension, SerialPort


class TaskConfig(BaseModel):
    animal: str
    # Only accepts paths ending in .bonsai
    workflow: Annotated[Path, PathWithExtension(".bonsai")]
    # COM1, COM2, ... on Windows; /dev/ttyUSB0, ... on Linux
    behavior_port: SerialPort
    trials: int = 100


config = TaskConfig(
    animal="mouse01",
    workflow=Path("src/main.bonsai"),
    behavior_port="COM3",
)

# Save the configuration, pointing editors to its JSON schema
save_model(config, "config.yaml", schema="config-schema.json")

# Load it back: the content is validated against TaskConfig
config = load_model(TaskConfig, "config.yaml")
print(config.behavior_port)
```

The saved `config.yaml` only holds the fields that differ from their default
values:

```yaml
# yaml-language-server: $schema=config-schema.json
animal: mouse01
workflow: src\main.bonsai
behavior_port: COM3
```

The first line lets editors with YAML language support (e.g. VS Code with the
YAML extension) validate and autocomplete the file, using the schema that
`TaskConfig.model_json_schema()` returns.

## Next steps

- [Loading and saving models](guide/io.md): YAML and JSON files in detail
- [NpzModel](guide/npz.md): models with long arrays, saved as `.npz` files
- [Types](guide/types.md): serial ports and paths with a given extension
- [GUI widgets](guide/gui.md): reusable PySide6 widgets for task launchers
