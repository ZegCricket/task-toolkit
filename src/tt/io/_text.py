import datetime
import json
from os import PathLike
from pathlib import Path
from typing import Any, TypeVar

import yaml
from pydantic import BaseModel

from tt.io._yaml import _format_timedelta, _ModelDumper

T = TypeVar("T", bound=BaseModel)


def _json_default(value: Any) -> str:
    """
    Converts a value that `json` can't serialize into a string.

    Parameters
    ----------
    value : Any
        The value to convert.

    Returns
    -------
    str
        The value as `HH:MM:SS` if it's a timedelta (the same format as in
        YAML files), or `str(value)` otherwise.
    """
    if isinstance(value, datetime.timedelta):
        return _format_timedelta(value)

    return str(value)


def load_model(cls: type[T], filepath: str | PathLike[str]) -> T:
    """
    Loads a model from a YAML or JSON file.

    Parameters
    ----------
    cls : type[T]
        The class of the model to load.
    filepath : str | PathLike[str]
        The path to the file containing the model. Its extension must be
        `.yaml`, `.yml` or `.json`.

    Returns
    -------
    T
        The model loaded from the file.

    Raises
    ------
    FileNotFoundError
        If the file doesn't exist.
    ValueError
        If the file extension isn't supported.
    pydantic.ValidationError
        If the content of the file isn't a valid `cls`.
    """
    path = Path(filepath).expanduser().resolve()

    if not path.exists():
        raise FileNotFoundError(f"Path does not exist: {path}")

    # Parse the file according to its extension
    with path.open("r", encoding="utf-8") as file:
        match path.suffix:
            case ".yaml" | ".yml":
                data = yaml.safe_load(file)
            case ".json":
                data = json.load(file)
            case _:
                raise ValueError(
                    "This function only supports YAML and JSON files. Files with "
                    f"extension {path.suffix} are not supported"
                )

    return cls.model_validate(data)


def save_model(
    model: BaseModel, filepath: str | PathLike[str], *, schema: str | None = None
) -> None:
    """
    Saves a model to a YAML or JSON file.

    Fields equal to their default value are not written. Paths and enums are
    written as strings, and durations (`datetime.timedelta`) as `HH:MM:SS`,
    with hours above 23 instead of days (e.g. `26:03:04`). Fractions of a
    second are kept, without trailing zeros (e.g. `00:00:01.5`).

    Parameters
    ----------
    model : BaseModel
        The model to save.
    filepath : str | PathLike[str]
        The path to the file. Its extension must be `.yaml`, `.yml` or
        `.json`.
    schema : str, optional
        The path or URL to the JSON schema of the model. In YAML files it is
        written as a `yaml-language-server` comment, and in JSON files as the
        `$schema` key.

    Raises
    ------
    ValueError
        If the file extension isn't supported.
    """
    path = Path(filepath).expanduser().resolve()

    match path.suffix:
        case ".yaml" | ".yml":
            # The dedicated dumper knows how to write paths, enums and timedeltas
            text = yaml.dump(
                model.model_dump(exclude_defaults=True),
                Dumper=_ModelDumper,
                default_flow_style=False,
                sort_keys=False,
            )

            # Add a header pointing to the schema, if there is one
            if schema is not None:
                text = f"# yaml-language-server: $schema={schema}\n" + text

            with path.open("w", encoding="utf-8") as file:
                file.write(text)

        case ".json":
            model_dict = model.model_dump(exclude_defaults=True)

            # Add a key pointing to the schema, if there is one
            if schema is not None:
                model_dict["$schema"] = schema

            with path.open("w", encoding="utf-8") as file:
                # Timedeltas use the same format as in YAML files
                json.dump(model_dict, file, default=_json_default)

        case _:
            raise ValueError(
                "This function only supports YAML and JSON files. Files with "
                f"extension {path.suffix} are not supported"
            )
