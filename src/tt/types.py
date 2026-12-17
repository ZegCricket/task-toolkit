import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any, cast

from pydantic import GetCoreSchemaHandler, GetJsonSchemaHandler
from pydantic.json_schema import JsonSchemaValue
from pydantic.types import StringConstraints
from pydantic_core import CoreSchema, PydanticCustomError, core_schema

__all__ = ["PathWithExtension", "SerialPort"]

# A serial port name. The accepted pattern depends on the platform the code
# runs on: COM1, COM2, ... on Windows and /dev/ttyUSB0, ... elsewhere
match sys.platform:
    case "win32":
        SerialPort = Annotated[
            str, StringConstraints(pattern=r"^COM[1-9]\d*$", to_lower=False)
        ]
    case _:
        SerialPort = Annotated[
            str, StringConstraints(pattern=r"^/dev/ttyUSB\d+$", to_lower=False)
        ]


@dataclass
class PathWithExtension:
    """
    Pydantic annotation that requires a path to have a given extension.

    Parameters
    ----------
    extension : str
        The required extension, including the leading dot (e.g. `".py"`).

    Raises
    ------
    ValueError
        If `extension` doesn't start with a single dot followed by at least
        one character.

    Examples
    --------
    >>> from typing import Annotated
    >>> from pydantic import BaseModel, FilePath
    >>> class Config(BaseModel):
    ...     workflow: Annotated[FilePath, PathWithExtension(".bonsai")]
    """

    extension: str

    def __post_init__(self) -> None:
        # Dataclass annotations aren't validated, so check the extension here
        if re.fullmatch(r"\.[^.]+", self.extension) is None:
            raise ValueError(
                f"Invalid extension {self.extension!r}: it must start with a "
                "dot, e.g. '.py'"
            )

    def __get_pydantic_core_schema__(
        self, source: Any, handler: GetCoreSchemaHandler
    ) -> CoreSchema:
        # Validate the path as usual, then check its extension
        return core_schema.with_info_after_validator_function(
            cast(core_schema.WithInfoValidatorFunction, self.validate_extension),
            handler(source),
        )

    def __get_pydantic_json_schema__(
        self, core_schema: core_schema.CoreSchema, handler: GetJsonSchemaHandler
    ) -> JsonSchemaValue:
        # Anchor the pattern to the end, so ".py" doesn't also match "a.pyc"
        field_schema = handler(core_schema)
        field_schema.update(pattern=re.escape(self.extension) + "$")
        return field_schema

    def validate_extension(self, path: Path, _: core_schema.ValidationInfo) -> Path:
        """
        Checks that a path has the required extension.

        Parameters
        ----------
        path : Path
            The path to check.
        _ : core_schema.ValidationInfo
            Information about the validation (unused).

        Returns
        -------
        Path
            The same path, if it has the required extension.

        Raises
        ------
        PydanticCustomError
            If the path has another extension.
        """
        if path.suffix == self.extension:
            return path

        raise PydanticCustomError(
            "path_extension_error", "Path does not have the right extension"
        )
