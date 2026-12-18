import json
from pathlib import Path
from typing import Annotated, Any, Optional

import numpy as np
import numpy.typing as npt
import pytest
from pydantic import BaseModel, ConfigDict, Field, ValidationError, create_model
from pydantic_core import PydanticSerializationError

from tt.io import NpzModel


class Microphone(BaseModel):
    model: str
    sensitivity: float


class Calibration(NpzModel):
    speaker: str
    # Saved and loaded under its field name, whatever the alias
    operator: str = Field(alias="operatorName")
    microphone: Microphone
    frequencies: np.ndarray
    counts: np.ndarray


class Tone(NpzModel):
    speaker: str
    tone_frequency: float


class CalibrationPlus(NpzModel):
    # Same fields as Calibration, plus a required one
    speaker: str
    operator: str
    microphone: Microphone
    frequencies: np.ndarray
    counts: np.ndarray
    temperature: float


class Holder(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    data: np.ndarray


class WithNestedArray(NpzModel):
    holder: Holder


def make_calibration(gains: np.ndarray | None = None) -> Calibration:
    # A calibration with a float array and an int array
    return Calibration(
        speaker="left",
        operatorName="ana",
        microphone=Microphone(model="GRAS 40BF", sensitivity=4.0),
        frequencies=np.linspace(1_000, 80_000, 50) if gains is None else gains,
        counts=np.arange(10, dtype=np.int32),
    )


# --- Saving and loading back ---


def test_round_trip(tmp_path: Path) -> None:
    calibration = make_calibration()
    path = tmp_path / "calib.npz"

    calibration.save(path)
    loaded = Calibration.load(path)

    # Arrays keep their values and dtypes
    np.testing.assert_array_equal(loaded.frequencies, calibration.frequencies)
    np.testing.assert_array_equal(loaded.counts, calibration.counts)
    assert loaded.frequencies.dtype == np.float64
    assert loaded.counts.dtype == np.int32

    # The other fields come back from the metadata
    assert loaded.speaker == "left"
    assert loaded.operator == "ana"
    assert loaded.microphone == calibration.microphone


def test_save_forces_npz_suffix(tmp_path: Path) -> None:
    make_calibration().save(tmp_path / "calib.bin")

    assert (tmp_path / "calib.npz").exists()
    assert not (tmp_path / "calib.bin").exists()


def test_load_forces_npz_suffix(tmp_path: Path) -> None:
    make_calibration().save(tmp_path / "calib.npz")

    # No suffix given: calib.npz is read
    assert Calibration.load(tmp_path / "calib").speaker == "left"


def test_save_returns_none(tmp_path: Path) -> None:
    assert make_calibration().save(tmp_path / "calib.npz") is None


def test_save_does_not_create_folders(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        make_calibration().save(tmp_path / "missing" / "calib.npz")


def test_file_layout(tmp_path: Path) -> None:
    path = tmp_path / "calib.npz"
    make_calibration().save(path)

    # The file can be read without pickle: metadata first, then the arrays in
    # the order the fields are declared
    with np.load(path, allow_pickle=False) as data:
        assert data.files == ["metadata", "frequencies", "counts"]
        metadata = json.loads(str(data["metadata"][()]))

    # Every non-array field is in the metadata, under its field name
    assert metadata == {
        "speaker": "left",
        "operator": "ana",
        "microphone": {"model": "GRAS 40BF", "sensitivity": 4.0},
    }


# --- Immutability ---


def test_model_is_frozen() -> None:
    calibration = make_calibration()

    # The assignment is what's being tested, so the type checker's
    # read-only error is expected here
    with pytest.raises(ValidationError):
        calibration.speaker = "right"  # ty: ignore[invalid-assignment]


def test_arrays_read_only_after_creation() -> None:
    calibration = make_calibration()

    with pytest.raises(ValueError):
        calibration.frequencies[0] = 0.0


def test_arrays_read_only_after_loading(tmp_path: Path) -> None:
    path = tmp_path / "calib.npz"
    make_calibration().save(path)
    loaded = Calibration.load(path)

    with pytest.raises(ValueError):
        loaded.frequencies[0] = 0.0


def test_caller_array_is_copied() -> None:
    gains = np.array([0.5, 0.7, 0.9])
    calibration = make_calibration(gains)

    # The model holds a read-only copy: the caller's array stays writable, and
    # changing it doesn't change the model
    gains[0] = 1.0
    assert calibration.frequencies[0] == 0.5
    assert not np.shares_memory(gains, calibration.frequencies)


# --- Errors ---


def test_load_rejects_other_subclass(tmp_path: Path) -> None:
    # A Calibration file has fields Tone doesn't know (extra="forbid")
    path = tmp_path / "calib.npz"
    make_calibration().save(path)

    with pytest.raises(ValidationError):
        Tone.load(path)


def test_load_rejects_missing_required_field(tmp_path: Path) -> None:
    # A Calibration file has no `temperature`, which CalibrationPlus requires
    path = tmp_path / "calib.npz"
    make_calibration().save(path)

    with pytest.raises(ValidationError):
        CalibrationPlus.load(path)


def test_load_file_without_metadata(tmp_path: Path) -> None:
    path = tmp_path / "plain.npz"
    np.savez(path, data=np.arange(3))

    with pytest.raises(ValueError):
        Calibration.load(path)


def test_load_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        Calibration.load(tmp_path / "missing.npz")


def test_reserved_metadata_field() -> None:
    # The error is raised when the class is defined, not when it's used
    with pytest.raises(TypeError):

        class Reserved(NpzModel):
            metadata: str


@pytest.mark.parametrize(
    "annotation",
    [
        np.ndarray | None,
        Optional[np.ndarray],  # noqa: UP045
        np.ndarray | list[float],
        # Arrays wrapped in Annotated or parametrized are detected too
        Annotated[np.ndarray, "marker"] | None,
        npt.NDArray[np.float64] | None,
    ],
)
def test_union_with_array_field(annotation: Any) -> None:
    # The error is raised when the class is defined, not when it's used
    with pytest.raises(TypeError):
        create_model("WithUnion", __base__=NpzModel, data=(annotation, None))


def test_nested_array_not_supported(tmp_path: Path) -> None:
    model = WithNestedArray(holder=Holder(data=np.arange(3)))

    with pytest.raises(PydanticSerializationError):
        model.save(tmp_path / "nested.npz")
