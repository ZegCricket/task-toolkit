import sys
from pathlib import Path
from typing import Annotated

import pytest
from pydantic import BaseModel, FilePath, ValidationError

from tt.types import PathWithExtension, SerialPort

# SerialPort picks its pattern from the platform the code runs on, so each
# platform only runs its own tests
windows_only = pytest.mark.skipif(
    sys.platform != "win32", reason="Windows serial port pattern"
)
non_windows_only = pytest.mark.skipif(
    sys.platform == "win32", reason="Linux serial port pattern"
)


class Devices(BaseModel):
    port: SerialPort


class Script(BaseModel):
    path: Annotated[Path, PathWithExtension(".py")]


class ExistingScript(BaseModel):
    path: Annotated[FilePath, PathWithExtension(".py")]


# --- SerialPort ---


@windows_only
@pytest.mark.parametrize("port", ["COM1", "COM9", "COM10", "COM255"])
def test_serial_port_accepts_windows_ports(port: str) -> None:
    assert Devices(port=port).port == port


@windows_only
@pytest.mark.parametrize(
    "port", ["COM0", "COM01", "COM", "COMx", "com3", "/dev/ttyUSB0"]
)
def test_serial_port_rejects_invalid_windows_ports(port: str) -> None:
    with pytest.raises(ValidationError):
        Devices(port=port)


@non_windows_only
@pytest.mark.parametrize("port", ["/dev/ttyUSB0", "/dev/ttyUSB12"])
def test_serial_port_accepts_linux_ports(port: str) -> None:
    assert Devices(port=port).port == port


@non_windows_only
@pytest.mark.parametrize("port", ["/dev/ttyACM0", "/dev/ttyUSB", "ttyUSB0", "COM3"])
def test_serial_port_rejects_invalid_linux_ports(port: str) -> None:
    with pytest.raises(ValidationError):
        Devices(port=port)


def test_serial_port_schema_pattern() -> None:
    # The schema carries the pattern of the platform the code runs on
    expected = r"^COM[1-9]\d*$" if sys.platform == "win32" else r"^/dev/ttyUSB\d+$"

    schema = Devices.model_json_schema()["properties"]["port"]

    assert schema["type"] == "string"
    assert schema["pattern"] == expected


# --- PathWithExtension ---


def test_path_with_extension_accepts_matching_path() -> None:
    assert Script(path=Path("main.py")).path == Path("main.py")


@pytest.mark.parametrize("path", ["main.yml", "main.pyc", "main"])
def test_path_with_extension_rejects_other_extensions(path: str) -> None:
    with pytest.raises(ValidationError):
        Script(path=Path(path))


def test_path_with_extension_keeps_base_type_checks(tmp_path: Path) -> None:
    # FilePath requires an existing file, even when the extension is right
    with pytest.raises(ValidationError):
        ExistingScript(path=tmp_path / "missing.py")

    # A directory isn't a file, even with a .py name
    folder = tmp_path / "package.py"
    folder.mkdir()
    with pytest.raises(ValidationError):
        ExistingScript(path=folder)

    # An existing file with the right extension is valid
    script = tmp_path / "main.py"
    script.touch()
    assert ExistingScript(path=script).path == script


@pytest.mark.parametrize("extension", ["py", "..py", ".", ""])
def test_path_with_extension_requires_leading_dot(extension: str) -> None:
    # The extension is checked when the annotation is created, not when a
    # model is validated
    with pytest.raises(ValueError):
        PathWithExtension(extension)


def test_path_with_extension_schema_pattern() -> None:
    schema = Script.model_json_schema()["properties"]["path"]

    assert schema["type"] == "string"
    # Anchored to the end, so "main.pyc" doesn't match
    assert schema["pattern"] == r"\.py$"
