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

- [ ] Split the package by concern:
  - `tt.io`: `load_model`/`save_model` (YAML/JSON) and the `.npz` base class
  - `tt.types`: `SerialPort`, `PathWithExtension` and future shared types
  - `tt.sgen`: JSON schema export and Bonsai.Sgen only
  - `tt.gui`: reusable widgets
- [ ] Define a public API for each subpackage (`__all__`) and add a `py.typed`
  marker
- [ ] `SerialPort`: the Windows pattern rejects `COM1`–`COM9`, and the UNIX
  pattern only accepts `/dev/ttyUSB*` (no `/dev/ttyACM*` or macOS ports)
- [ ] `PathWithExtension`: reject extensions without a leading dot (open TODO
  in `tests/test_types.py`)
- [ ] `save_model`: stop registering YAML representers globally on every call,
  and handle `PosixPath` as well as `WindowsPath`
- [ ] `load_model`/`save_model`: use `model_validate`, open files with an
  explicit encoding, and accept the same path types everywhere
- [ ] `generate_schema`: don't rely on paths relative to the current working
  directory, and create the output folders if they are missing
- [ ] Explore the new `bonsai-sgen` Python package and adapt the current
  `bonsai_sgen`/`generate_schema` solution to it
- [ ] `export_schema`: fix its type hints (it also accepts a list of models)
- [ ] `ResolutionWidget`: remove the leftover `self._type = type`
- [ ] `SerialComboBox`: stop importing the private
  `harp.device.client._transport` module
- [ ] `ExplorerWidget`: rename the `type` parameter, which shadows the builtin
- [ ] Update `tests/test_types.py`, which expects an outdated `SerialPort`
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
