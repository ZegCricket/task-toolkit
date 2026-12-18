import datetime
import json
from enum import StrEnum
from pathlib import Path, PurePosixPath, PureWindowsPath

import pytest
import yaml
from pydantic import BaseModel, ValidationError
from yaml.representer import RepresenterError

from tt.io import load_model, save_model


class Side(StrEnum):
    LEFT = "left"
    RIGHT = "right"


class Reward(BaseModel):
    volume: float
    valve: int


class Session(BaseModel):
    animal: str
    trials: int = 100
    side: Side
    output: Path
    duration: datetime.timedelta
    reward: Reward


class Defaults(BaseModel):
    animal: str = "mouse01"
    trials: int = 100


class Timed(BaseModel):
    duration: datetime.timedelta


class Paths(BaseModel):
    posix: PurePosixPath
    windows: PureWindowsPath
    side: Side


SESSION = Session(
    animal="mouse01",
    side=Side.RIGHT,
    output=Path("data/session"),
    duration=datetime.timedelta(hours=1, minutes=15),
    reward=Reward(volume=2.5, valve=1),
)


def read_saved(path: Path) -> dict:
    # Parse a saved file with the standard loaders, independently of tt.io
    text = path.read_text(encoding="utf-8")
    return json.loads(text) if path.suffix == ".json" else yaml.safe_load(text)


# --- Saving and loading back ---


@pytest.mark.parametrize("suffix", [".yaml", ".yml", ".json"])
@pytest.mark.parametrize("as_str", [False, True], ids=["Path", "str"])
def test_round_trip(tmp_path: Path, suffix: str, as_str: bool) -> None:
    path = tmp_path / f"session{suffix}"
    filepath = str(path) if as_str else path

    save_model(SESSION, filepath)

    assert load_model(Session, filepath) == SESSION


@pytest.mark.parametrize("suffix", [".yaml", ".json"])
def test_save_excludes_defaults(tmp_path: Path, suffix: str) -> None:
    # `trials` keeps its default, so it isn't written
    path = tmp_path / f"session{suffix}"
    save_model(SESSION, path)
    assert "trials" not in read_saved(path)

    # A model with only default values is saved as an empty mapping
    path = tmp_path / f"defaults{suffix}"
    save_model(Defaults(), path)
    assert read_saved(path) == {}


# --- JSON schema reference ---


def test_save_yaml_schema_header(tmp_path: Path) -> None:
    path = tmp_path / "session.yaml"

    save_model(SESSION, path, schema="session-schema.json")

    first_line = path.read_text(encoding="utf-8").splitlines()[0]
    assert first_line == "# yaml-language-server: $schema=session-schema.json"


def test_save_json_schema_key(tmp_path: Path) -> None:
    path = tmp_path / "session.json"

    save_model(SESSION, path, schema="session-schema.json")

    assert read_saved(path)["$schema"] == "session-schema.json"
    # The extra key is ignored when loading (pydantic ignores unknown keys)
    assert load_model(Session, path) == SESSION


@pytest.mark.parametrize("suffix", [".yaml", ".json"])
def test_save_without_schema(tmp_path: Path, suffix: str) -> None:
    path = tmp_path / f"session{suffix}"

    save_model(SESSION, path)

    text = path.read_text(encoding="utf-8")
    assert "yaml-language-server" not in text
    assert "$schema" not in text


# --- How values are written ---


@pytest.mark.parametrize("suffix", [".yaml", ".json"])
@pytest.mark.parametrize(
    ("duration", "expected"),
    [
        (datetime.timedelta(seconds=30), "00:00:30"),
        (datetime.timedelta(hours=1, minutes=15), "01:15:00"),
        # Days are folded into the hours
        (datetime.timedelta(days=1, hours=2, minutes=3, seconds=4), "26:03:04"),
        # Fractions of a second are kept, without trailing zeros
        (datetime.timedelta(seconds=1.5), "00:00:01.5"),
        (datetime.timedelta(seconds=1, milliseconds=250), "00:00:01.25"),
        (datetime.timedelta(seconds=1, microseconds=1), "00:00:01.000001"),
    ],
)
def test_duration_format(
    tmp_path: Path, suffix: str, duration: datetime.timedelta, expected: str
) -> None:
    path = tmp_path / f"timed{suffix}"

    save_model(Timed(duration=duration), path)

    assert read_saved(path)["duration"] == expected


@pytest.mark.parametrize("suffix", [".yaml", ".json"])
@pytest.mark.parametrize(
    "duration",
    [
        # Above 24 hours, written as "26:03:04"
        datetime.timedelta(days=1, hours=2, minutes=3, seconds=4),
        # With a fraction of a second, written as "26:03:04.5"
        datetime.timedelta(days=1, hours=2, minutes=3, seconds=4.5),
        # Down to the microsecond, written as "00:00:00.000001"
        datetime.timedelta(microseconds=1),
    ],
)
def test_duration_loads_back(
    tmp_path: Path, suffix: str, duration: datetime.timedelta
) -> None:
    # The duration is read back intact, without losing precision
    model = Timed(duration=duration)
    path = tmp_path / f"timed{suffix}"

    save_model(model, path)

    assert load_model(Timed, path) == model


def test_paths_and_enums_written_as_strings(tmp_path: Path) -> None:
    model = Paths(
        posix=PurePosixPath("/dev/ttyUSB0"),
        windows=PureWindowsPath("C:/data"),
        side=Side.LEFT,
    )
    path = tmp_path / "paths.yaml"

    save_model(model, path)

    # yaml.safe_load would fail on Python-specific tags, so plain strings are
    # what was written
    assert read_saved(path) == {
        "posix": "/dev/ttyUSB0",
        "windows": "C:\\data",
        "side": "left",
    }


def test_save_leaves_safe_dumper_untouched(tmp_path: Path) -> None:
    save_model(SESSION, tmp_path / "session.yaml")

    # The representers were registered on a dedicated dumper, so the global
    # SafeDumper still can't write paths
    with pytest.raises(RepresenterError):
        yaml.safe_dump({"output": Path("data")})


# --- Errors ---


def test_save_unsupported_extension(tmp_path: Path) -> None:
    path = tmp_path / "session.txt"

    with pytest.raises(ValueError):
        save_model(SESSION, path)

    assert not path.exists()


def test_load_unsupported_extension(tmp_path: Path) -> None:
    path = tmp_path / "session.txt"
    path.write_text("animal: mouse01\n", encoding="utf-8")

    with pytest.raises(ValueError):
        load_model(Session, path)


def test_load_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_model(Session, tmp_path / "missing.yaml")


@pytest.mark.parametrize(
    "content",
    [
        # Required fields are missing
        "animal: mouse01\n",
        # `trials` has the wrong type
        "animal: mouse01\ntrials: many\nside: left\noutput: data\nduration: '00:10:00'\nreward: {volume: 1.0, valve: 0}\n",
    ],
    ids=["missing-field", "wrong-type"],
)
def test_load_invalid_content(tmp_path: Path, content: str) -> None:
    path = tmp_path / "session.yaml"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(ValidationError):
        load_model(Session, path)
