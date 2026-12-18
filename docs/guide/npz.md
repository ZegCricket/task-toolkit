# NpzModel

`NpzModel` is a base class for pydantic models saved as a single `.npz` file
(NumPy's archive format). Use it for models that hold long arrays, such as
calibration results, or settings that users shouldn't edit by hand as easily
as a YAML or JSON file.

## Defining and saving a model

A subclass only declares its fields. Array fields are plain `np.ndarray`:

```python
import numpy as np
from pydantic import BaseModel

from tt.io import NpzModel


class Microphone(BaseModel):
    model: str
    sensitivity: float


class SpeakerCalibration(NpzModel):
    speaker: str
    microphone: Microphone
    frequencies: np.ndarray
    gains: np.ndarray
    noise_floor: np.ndarray | None = None


calibration = SpeakerCalibration(
    speaker="left",
    microphone=Microphone(model="GRAS 40BF", sensitivity=4.0),
    frequencies=np.linspace(1_000, 80_000, 500),
    gains=np.random.default_rng(0).uniform(0.1, 1.0, 500),
)

calibration.save("left_speaker.npz")
```

`save` always writes a `.npz` file: its suffix is replaced if needed, so
`calibration.save("left_speaker")` writes `left_speaker.npz` too. The folder
must already exist.

## Loading

```python
calibration = SpeakerCalibration.load("left_speaker.npz")
print(calibration.microphone.model)  # GRAS 40BF
print(calibration.gains.shape)  # (500,)
```

`load` forces the `.npz` suffix in the same way. It raises:

- `FileNotFoundError` if the file doesn't exist
- `ValueError` if the file wasn't saved by an `NpzModel` (it has no metadata
  entry)
- `pydantic.ValidationError` if the fields in the file don't match the class

### Rejecting files of another class

`NpzModel` forbids unknown fields. Loading a file saved by another subclass
therefore fails when the file has fields the class doesn't know, or misses
fields the class requires:

```python
from pydantic import ValidationError


class ToneCalibration(NpzModel):
    speaker: str
    tone_frequency: float


try:
    ToneCalibration.load("left_speaker.npz")
except ValidationError as error:
    print(error.error_count(), "validation errors")
```

A file still loads into another class that has all of its fields, if every
extra field of that class has a default value.

## File layout

The file holds one entry per array field, stored natively by NumPy, and a
`metadata` entry with every other field as JSON (in a 0-d unicode array). It
can be inspected without `task-toolkit`, and without pickle:

```python
with np.load("left_speaker.npz") as data:
    print(data.files)  # ['metadata', 'frequencies', 'gains']
    print(data["metadata"][()])
```

```text
['metadata', 'frequencies', 'gains']
{"speaker":"left","microphone":{"model":"GRAS 40BF","sensitivity":4.0},"noise_floor":null}
```

An optional array that is `None` is stored in the metadata as `null`.

## Read-only arrays

The model is frozen, and its arrays are read-only, so their contents can't be
changed either:

```python
try:
    calibration.gains[0] = 2.0
except ValueError as error:
    print(error)  # assignment destination is read-only
```

When creating a model, the arrays you pass aren't copied: the model holds
read-only views of them. Your own array stays writable, and changing it also
changes what the model sees. Pass a copy (`gains.copy()`) to keep them
independent. Arrays loaded from a file aren't shared with anything.

## Limitations

- Only top-level array fields are stored natively. Arrays inside nested
  models, lists or dicts aren't supported: `save` raises a pydantic
  serialization error. Nested models without arrays (like `microphone` above)
  are stored in the metadata.
- A field can't be named `metadata`, since that's the name of the metadata
  entry. Defining such a subclass raises a `TypeError`.
