# task-toolkit

This repository contains the code for the `task-toolkit` Python package that can
be used to aid the development of Bonsai projects.

The package is divided into 3 modules:

- `io` - helper code for loading and saving pydantic models from and to YAML,
  JSON and `.npz` files (`NpzModel`, for models holding long arrays).
- `types` - common types for pydantic models (e.g. serial ports).
- `gui` - helper code for the development of GUIs for behavioral tasks.

## Installation

The package isn't published on PyPI yet, so install it from GitHub. With
[uv](https://docs.astral.sh/uv/):

```bash
uv add git+https://github.com/ZegCricket/task-toolkit
```

Or with pip:

```bash
pip install git+https://github.com/ZegCricket/task-toolkit
```

The package is imported as `tt` and requires Python 3.11 or newer.

## Documentation

Click [here](https://zegcricket.github.io/task-toolkit/) to go to the
documentation.
