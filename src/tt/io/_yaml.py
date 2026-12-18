import datetime
from enum import StrEnum
from pathlib import PurePath

import yaml
from yaml.representer import SafeRepresenter


class _ModelDumper(yaml.SafeDumper):
    """
    YAML dumper used to save models.

    It extends `yaml.SafeDumper` with representers for types that pydantic
    leaves as Python objects in `model_dump`, without modifying the global
    `yaml.SafeDumper`.
    """


def _format_timedelta(td: datetime.timedelta) -> str:
    """
    Formats a timedelta as `HH:MM:SS[.ffffff]`.

    Parameters
    ----------
    td : datetime.timedelta
        The timedelta to format.

    Returns
    -------
    str
        The formatted timedelta, e.g. `00:00:30`. Hours aren't capped at 23,
        so one day, two hours, three minutes and four seconds is `26:03:04`.
        Fractions of a second are kept, without trailing zeros (1.5 seconds is
        `00:00:01.5`).
    """
    # Work with whole microseconds (the resolution of a timedelta), so no
    # precision is lost to floating point
    total_microseconds = td // datetime.timedelta(microseconds=1)
    total_seconds, microseconds = divmod(total_microseconds, 1000000)

    # Split the seconds into hours, minutes and seconds. Days are folded into
    # the hours
    hours, rem = divmod(total_seconds, 3600)
    minutes, seconds = divmod(rem, 60)
    text = f"{hours:02}:{minutes:02}:{seconds:02}"

    # Append the fraction only when there is one, without trailing zeros
    if microseconds:
        text += f".{microseconds:06}".rstrip("0")

    return text


def _timedelta_representer(
    dumper: yaml.SafeDumper, td: datetime.timedelta
) -> yaml.Node:
    """
    Represents a timedelta as a YAML string (see `_format_timedelta`).

    Parameters
    ----------
    dumper : yaml.SafeDumper
        The dumper writing the document.
    td : datetime.timedelta
        The timedelta to represent.

    Returns
    -------
    yaml.Node
        The scalar node holding the formatted timedelta.
    """
    return dumper.represent_scalar("tag:yaml.org,2002:str", _format_timedelta(td))


def _path_representer(dumper: yaml.SafeDumper, path: PurePath) -> yaml.Node:
    """
    Represents a path as a YAML string.

    Parameters
    ----------
    dumper : yaml.SafeDumper
        The dumper writing the document.
    path : PurePath
        The path to represent.

    Returns
    -------
    yaml.Node
        The scalar node holding the path.
    """
    return dumper.represent_scalar("tag:yaml.org,2002:str", str(path))


# Register the representers once, on the dedicated dumper only. The multi
# representers also apply to subclasses (WindowsPath, PosixPath, any StrEnum)
_ModelDumper.add_representer(datetime.timedelta, _timedelta_representer)
_ModelDumper.add_multi_representer(PurePath, _path_representer)
_ModelDumper.add_multi_representer(StrEnum, SafeRepresenter.represent_str)
