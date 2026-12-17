# Roadmap

This roadmap tracks the work needed before the first release of `task-toolkit`
and the ideas planned after it. Each checkbox is a single feature or fix. Tick
it once it has been implemented and validated.

## Open decisions

- [ ] **Name of the `.npz` base class and its module.** It started as
  `CalibrationFormatBase` in `npz_format.py`, but it is meant for any model that
  holds long arrays plus metadata. Candidates:
  - `tt.arrays` / `ArrayModel`: named after its content
  - `tt.npz` / `NpzModel`: named after the file format
  - `tt.records` / `DataRecord`: named after its role
- [ ] **Import name `tt`.** It is short, but it can clash with other packages
  that install a `tt` module. Decide whether to keep it before the first
  release.
- [ ] **Optional dependencies.** Decide whether PySide6 and `harp-serial` should
  become a `gui` extra (`pip install task-toolkit[gui]`), so that projects that
  only use the I/O helpers don't have to install Qt.

## 1. Tooling and housekeeping

> [!IMPORTANT]
> This milestone is a manual step: the maintainer sets up and installs the
> tools and hooks by hand.

- [x] Configure `ruff` (linting and formatting) in `pyproject.toml`
- [x] Keep `rumdl` for Markdown (`.rumdl.toml` already exists)
- [x] Add `ty` as the type checker
- [x] Add a `.pre-commit-config.yaml` with ruff, ruff-format, rumdl, ty,
  `uv-lock` and basic hooks (trailing whitespace, end of file, YAML/TOML
  checks)
- [x] Declare `numpy` as a dependency (it is only installed indirectly through
  harp packages today)
- [x] Fix the GitHub social link in `zensical.toml` (still points to
  `task-utils`)
- [x] Move the hardware script `tests/test.py` out of `tests/` (e.g. into an
  `examples/` folder)

## 2. Restructure and fix existing code

Breaking changes are cheap before the first release, so do them now.

- [x] Split the package by concern:
  - `tt.io`: `load_model`/`save_model` (YAML/JSON). The `.npz` base class moves
    here in milestone 3
  - `tt.types`: `SerialPort`, `PathWithExtension` and future shared types
  - `tt.sgen`: removed, replaced by the `bonsai-sgen` package (which is no
    longer a dependency of `tt`)
  - `tt.gui`: reusable widgets
- [x] Define a public API for each subpackage (`__all__`) and add a `py.typed`
  marker
- [x] `SerialPort`: accept `COM1`–`COM9` on Windows (UNIX stays
  `/dev/ttyUSB*` only)
- [x] `PathWithExtension`: reject extensions without a leading dot
- [x] `PathWithExtension`: anchor the JSON schema pattern to the end of the
  path (`\.py$` instead of `\.py`)
- [x] `save_model`: stop registering YAML representers globally on every call,
  and handle `PosixPath` as well as `WindowsPath`
- [x] `load_model`/`save_model`: use `model_validate`, open files with an
  explicit encoding, and accept the same path types everywhere
- [x] Write durations as `HH:MM:SS` (no days part) in both YAML and JSON
- [x] `generate_schema`: resolved by switching to `bonsai-sgen` (the function
  was removed)
- [x] Explore the new `bonsai-sgen` Python package and adapt the current
  solution to it: schema export and C# generation now use its CLI
- [x] `export_schema`: resolved by switching to `bonsai-sgen` (the function was
  removed)
- [x] `ResolutionWidget`: remove the leftover `self._type = type`
- [x] `SerialComboBox`: stop importing the private
  `harp.device.client._transport` module
- [x] `ExplorerWidget`: rename the `type` parameter to `explorer_type`
- [x] Update `tests/test_types.py`, which expected an outdated `SerialPort`
  pattern

## 3. `.npz` base class

- [ ] Settle the name (see [Open decisions](#open-decisions))
- [ ] Enforce the `kind` field on subclasses (e.g. in `__init_subclass__`)
  instead of only documenting it
- [ ] Make array fields read-only after loading, so that `frozen=True` also
  protects them
- [ ] Decide how to declare and validate array fields (dtype/shape) instead of
  `arbitrary_types_allowed`
- [ ] Decide whether nested models with arrays are supported
- [ ] Align its `save`/`load` signatures with `tt.io` (path types, return
  values, errors)

## 4. Docstrings, comments and documentation

- [ ] Add numpy-style docstrings everywhere (`sgen/_utils.py` uses Google style
  and the widgets have none)
- [ ] Add comments to the code that needs them
- [ ] Write the installation section of `README.md`
- [ ] Add a "Getting started" page to the docs
- [ ] Add a user guide page with examples for each module (I/O, types, `.npz`
  models, Sgen, GUI widgets)
- [ ] Add API pages for every module (the GUI page is still "under
  construction")

## 5. Tests

- [ ] Agree on the test suite. Candidates: YAML/JSON round trips, types,
  `.npz` round trips, `kind` mismatch, schema export
- [ ] Decide whether to test the GUI widgets (e.g. with `pytest-qt`, a new
  dependency)

## 6. First release (0.1.0)

- [ ] Tag and publish `0.1.0`

## 7. After the first release: GUI launcher template

The goal is to stop rewriting the same launcher GUI in every task project. The
template ships inside this package.

- [ ] List what launchers in existing task projects have in common (choosing
  the config file, serial ports, output folder, starting the Bonsai workflow,
  ...)
- [ ] Split that list into reusable runtime parts in `tt.gui` (e.g. a base
  launcher window) and parts that have to be generated per project
- [ ] Add a base launcher window that loads/saves its settings through `tt.io`
- [ ] Add a helper to start a Bonsai workflow with its properties (`-p:`
  arguments)
- [ ] Use Jinja2 for the templates (a new dependency, so confirm before adding
  it)
- [ ] Add a CLI entry point (e.g. `tt new`) that renders the template into a
  new project

## Parking lot

Ideas that are worth keeping but are not planned yet.

- [ ] Add a CI workflow that runs the pre-commit hooks and `pytest` on pull
  requests
