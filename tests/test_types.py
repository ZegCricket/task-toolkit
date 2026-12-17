import sys
from pathlib import Path
from typing import Annotated

import pytest
from pydantic import BaseModel
from pydantic.types import FilePath
from pydantic_core import ValidationError

from tt.types import PathWithExtension, SerialPort

if sys.platform == "win32":
    VALID_PORT = "COM3"
    OTHER_PLATFORM_PORT = "/dev/ttyUSB92"
    PORT_PATTERN = "^COM[1-9]\\d*$"
else:
    VALID_PORT = "/dev/ttyUSB92"
    OTHER_PLATFORM_PORT = "COM3"
    PORT_PATTERN = "^/dev/ttyUSB\\d+$"


class ExampleModel(BaseModel):
    path: Annotated[FilePath, PathWithExtension(".py")]
    serial_port: SerialPort


def test_types():
    # TODO: make the first line fail
    # with pytest.raises(ValidationError):
    # new_type = Annotated[FilePath, PathWithExtension("py")]

    ExampleModel(path=Path("./tests/__init__.py"), serial_port=VALID_PORT)

    # A port of the other platform is rejected
    with pytest.raises(ValidationError):
        ExampleModel(path=Path("./tests/__init__.py"), serial_port=OTHER_PLATFORM_PORT)

    with pytest.raises(ValidationError):
        ExampleModel(path=Path("./tests/__init__.py"), serial_port="COMx")

    with pytest.raises(ValidationError):
        ExampleModel(path=Path("./tests/__init__.yml"), serial_port=VALID_PORT)

    with pytest.raises(ValidationError):
        ExampleModel(path=Path("./tests"), serial_port=VALID_PORT)

    json_schema = ExampleModel.model_json_schema()
    assert json_schema["properties"]["path"]["pattern"] == "\\.py$"
    assert json_schema["properties"]["path"]["type"] == "string"
    assert json_schema["properties"]["serial_port"]["pattern"] == PORT_PATTERN
    assert json_schema["properties"]["serial_port"]["type"] == "string"
