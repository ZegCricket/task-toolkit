# Types

`tt.types` has pydantic types that come up often in task configurations.

## SerialPort

`SerialPort` is a string that must be a serial port name. The accepted names
depend on the platform the code runs on:

- Windows: `COM1`, `COM2`, ...
- Linux: `/dev/ttyUSB0`, `/dev/ttyUSB1`, ...

```python
from pydantic import BaseModel, ValidationError

from tt.types import SerialPort


class Devices(BaseModel):
    behavior: SerialPort


Devices(behavior="COM3")  # OK on Windows

try:
    Devices(behavior="COM0")
except ValidationError as error:
    print(error.errors()[0]["msg"])
    # String should match pattern '^COM[1-9]\d*$'
```

The pattern is also written to the JSON schema of the model. A schema exported
on Windows therefore only accepts Windows port names, and one exported on Linux
only accepts Linux ones.

## PathWithExtension

`PathWithExtension` is an annotation that requires a path to have a given
extension. Add it to a path type with `Annotated`:

```python
from pathlib import Path
from typing import Annotated

from pydantic import BaseModel, FilePath, ValidationError

from tt.types import PathWithExtension


class Task(BaseModel):
    # Any path ending in .bonsai
    workflow: Annotated[Path, PathWithExtension(".bonsai")]
    # An existing file ending in .csv
    trials: Annotated[FilePath, PathWithExtension(".csv")] | None = None


Task(workflow=Path("src/main.bonsai"))  # OK

try:
    Task(workflow=Path("src/main.py"))
except ValidationError as error:
    print(error.errors()[0]["msg"])
    # Path does not have the right extension
```

The base type does its own checks first (e.g. `FilePath` requires the file to
exist), then the extension is checked.

The extension must include the leading dot: `PathWithExtension("bonsai")`
raises a `ValueError`.

In the JSON schema, the field gets a pattern that matches the end of the path,
so editors flag a wrong extension too:

```python
print(Task.model_json_schema()["properties"]["workflow"])
# {'format': 'path', 'pattern': '\\.bonsai$', 'title': 'Workflow', 'type': 'string'}
```
