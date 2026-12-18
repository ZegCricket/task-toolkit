import json
from os import PathLike
from pathlib import Path
from typing import Any, Self

import numpy as np
from pydantic import BaseModel, ConfigDict, model_validator

METADATA_KEY = "metadata"


def _read_only(array: np.ndarray) -> np.ndarray:
    """
    Returns a read-only view of an array.

    Parameters
    ----------
    array : np.ndarray
        The array to protect. It isn't modified, so it stays writable.

    Returns
    -------
    np.ndarray
        A view sharing the data of `array` (nothing is copied) that can't be
        written to.
    """
    view = array.view()
    view.flags.writeable = False
    return view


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
    - The model is frozen, and its arrays are read-only views, so their
      contents can't be changed either. An array passed when creating a model
      isn't copied, so the caller's own array stays writable.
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

    @model_validator(mode="before")
    @classmethod
    def _make_arrays_read_only(cls, data: Any) -> Any:
        if isinstance(data, dict):
            return {
                key: _read_only(value) if isinstance(value, np.ndarray) else value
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
