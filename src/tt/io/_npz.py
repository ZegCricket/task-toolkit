import json
from os import PathLike
from pathlib import Path
from types import UnionType
from typing import Annotated, Any, Self, Union, get_args, get_origin

import numpy as np
from pydantic import BaseModel, ConfigDict, model_validator

METADATA_KEY = "metadata"


def _read_only_copy(array: np.ndarray) -> np.ndarray:
    """
    Returns a read-only copy of an array.

    Parameters
    ----------
    array : np.ndarray
        The array to copy. It isn't modified, so it stays writable.

    Returns
    -------
    np.ndarray
        A copy of `array` that doesn't share its data and can't be written to.
    """
    copy = array.copy()
    copy.flags.writeable = False
    return copy


def _is_array_type(annotation: Any) -> bool:
    """
    Checks whether a type annotation is an array type.

    Parameters
    ----------
    annotation : Any
        The type annotation to check.

    Returns
    -------
    bool
        True for `np.ndarray`, its subclasses, its parametrized forms and type
        aliases of it (e.g. `npt.NDArray[np.float64]`), also when wrapped in
        `Annotated`.
    """
    # Unwrap the annotation until a plain type (or a union) remains
    while True:
        if get_origin(annotation) is Annotated:
            # Annotated[X, ...] -> X
            annotation = get_args(annotation)[0]
        elif hasattr(annotation, "__value__"):
            # `type Alias = X` -> X. Checked by attribute, since TypeAliasType
            # only exists from Python 3.12
            annotation = annotation.__value__
        elif get_origin(annotation) is not None and get_origin(annotation) not in (
            Union,
            UnionType,
        ):
            # Parametrized forms, e.g. np.ndarray[...] -> np.ndarray, or
            # npt.NDArray[np.float64] -> npt.NDArray
            annotation = get_origin(annotation)
        else:
            break

    return isinstance(annotation, type) and issubclass(annotation, np.ndarray)


def _is_union_with_array(annotation: Any) -> bool:
    """
    Checks whether a type annotation is a union that includes an array type.

    Parameters
    ----------
    annotation : Any
        The type annotation to check.

    Returns
    -------
    bool
        True for annotations such as `np.ndarray | None` or
        `np.ndarray | list[float]`.
    """
    # Both `X | Y` and `Optional[X]` have Union as their origin
    if get_origin(annotation) not in (Union, UnionType):
        return False

    return any(_is_array_type(arg) for arg in get_args(annotation))


class NpzModel(BaseModel):
    """
    Base class of models saved as a single `.npz` file.

    It suits models holding long arrays and/or settings that shouldn't be
    edited by hand (unlike YAML or JSON files). A subclass only declares its
    fields, and `save`/`load` handle the file format.

    The file holds one entry per top-level `np.ndarray` field, stored natively,
    and a `metadata` entry: a 0-d unicode array with every other field as
    JSON. The file can therefore be read without pickle.

    Notes
    -----
    - The model is frozen, and its arrays are read-only copies, so their
      contents can't be changed either. An array passed when creating a model
      is copied, so the caller's own array stays writable and changing it
      doesn't change the model.
    - Array fields can't be unions (e.g. `np.ndarray | None`): defining such a
      subclass raises a `TypeError`.
    - Unknown fields are forbidden (`extra="forbid"`). Together with the
      required fields, this makes `load` reject a file saved by another
      subclass.
    - Arrays inside nested models, lists or dicts aren't supported: saving
      them raises a pydantic serialization error. Nested models without
      arrays are stored in the metadata.
    - A subclass can't have a field named `metadata`, as it would collide with
      the metadata entry.

    Examples
    --------
    >>> import numpy as np
    >>> class Calibration(NpzModel):
    ...     speaker: str
    ...     frequencies: np.ndarray
    ...     gains: np.ndarray
    >>> calibration = Calibration(
    ...     speaker="left",
    ...     frequencies=np.array([1000.0, 2000.0]),
    ...     gains=np.array([0.5, 0.7]),
    ... )
    >>> calibration.save("left_speaker.npz")
    >>> Calibration.load("left_speaker.npz").speaker
    'left'
    """

    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True, extra="forbid")

    @classmethod
    def __pydantic_init_subclass__(cls, **kwargs: Any) -> None:
        super().__pydantic_init_subclass__(**kwargs)

        if METADATA_KEY in cls.model_fields:
            raise TypeError(
                f"{cls.__name__} can't have a field named {METADATA_KEY!r}: "
                "the name is reserved for the metadata entry of the .npz file"
            )

        # An array field must always hold an array, so the entries of the file
        # don't depend on the values of the model
        for name, field in cls.model_fields.items():
            if _is_union_with_array(field.annotation):
                raise TypeError(
                    f"{cls.__name__}.{name} can't be a union with an array "
                    f"({field.annotation}): array fields must always hold an array"
                )

    @model_validator(mode="before")
    @classmethod
    def _copy_arrays_read_only(cls, data: Any) -> Any:
        # Store read-only copies, so changing the caller's arrays doesn't
        # change the model
        if isinstance(data, dict):
            return {
                key: _read_only_copy(value) if isinstance(value, np.ndarray) else value
                for key, value in data.items()
            }

        return data

    def _array_fields(self) -> set[str]:
        return {
            name
            for name in type(self).model_fields
            if isinstance(getattr(self, name), np.ndarray)
        }

    def save(self, filepath: str | PathLike[str]) -> None:
        """
        Saves the model to a `.npz` file.

        Parameters
        ----------
        filepath : str | PathLike[str]
            The path to the file. Its suffix is replaced by `.npz`. The folder
            must already exist.

        Raises
        ------
        pydantic_core.PydanticSerializationError
            If an array is stored anywhere other than a top-level field.
        """
        path = Path(filepath).expanduser().resolve().with_suffix(".npz")

        # Split the fields into native arrays and JSON metadata. Field names
        # are used instead of aliases, so `load` can always read them back
        array_fields = self._array_fields()
        # Keep the declaration order of the fields, so the file layout is stable
        arrays = {
            name: getattr(self, name)
            for name in type(self).model_fields
            if name in array_fields
        }
        metadata = self.model_dump_json(exclude=array_fields, by_alias=False)

        # The metadata is stored as a 0-d unicode array, readable without pickle
        entries = {METADATA_KEY: np.array(metadata), **arrays}
        np.savez(path, allow_pickle=False, **entries)

    @classmethod
    def load(cls, filepath: str | PathLike[str]) -> Self:
        """
        Loads a model from a `.npz` file.

        Parameters
        ----------
        filepath : str | PathLike[str]
            The path to the file. Its suffix is replaced by `.npz`.

        Returns
        -------
        Self
            The model loaded from the file.

        Raises
        ------
        FileNotFoundError
            If the file doesn't exist.
        ValueError
            If the file has no metadata entry, so it wasn't saved by a
            `NpzModel`.
        pydantic.ValidationError
            If the file was saved by another subclass (unknown or missing
            fields) or its fields are invalid.
        """
        path = Path(filepath).expanduser().resolve().with_suffix(".npz")

        if not path.exists():
            raise FileNotFoundError(f"Path does not exist: {path}")

        # Read every entry while the file is open
        with np.load(path, allow_pickle=False) as data:
            if METADATA_KEY not in data.files:
                raise ValueError(f"{path} is not a NpzModel file")

            metadata = json.loads(str(data[METADATA_KEY][()]))
            arrays = {key: data[key] for key in data.files if key != METADATA_KEY}

        # The metadata was saved with field names, so validate by name
        return cls.model_validate({**metadata, **arrays}, by_name=True)
