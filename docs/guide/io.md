# Loading and saving models

`tt.io` has two functions to save any pydantic model to a YAML or JSON file and
load it back:

- `save_model(model, filepath, *, schema=None)`
- `load_model(cls, filepath)`

The format is chosen from the file extension: `.yaml` or `.yml` for YAML,
`.json` for JSON. Any other extension raises a `ValueError`.

## Saving

```python
import datetime
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel

from tt.io import save_model


class Side(StrEnum):
    LEFT = "left"
    RIGHT = "right"


class Session(BaseModel):
    animal: str
    side: Side = Side.LEFT
    duration: datetime.timedelta = datetime.timedelta(minutes=30)
    output: Path = Path("data")


session = Session(
    animal="mouse01",
    side=Side.RIGHT,
    duration=datetime.timedelta(hours=1, minutes=15),
)

save_model(session, "session.yaml")
save_model(session, "session.json")
```

`session.yaml`:

```yaml
animal: mouse01
side: right
duration: 01:15:00
```

`session.json`:

```json
{"animal": "mouse01", "side": "right", "duration": "01:15:00"}
```

A few things to note:

- Fields equal to their default value aren't written (`output` above), so a
  file only holds what differs from the defaults.
- Enums and paths are written as plain strings.
- Durations (`datetime.timedelta`) are written as `HH:MM:SS` in both formats.
  There's no days part: hours go above 23 instead (one day and two hours is
  `26:00:00`). Fractions of a second are kept, without trailing zeros (1.5
  seconds is `00:00:01.5`).

### Pointing to a JSON schema

Pass `schema` to say where the JSON schema of the model is (a path or a URL):

```python
save_model(session, "session.yaml", schema="session-schema.json")
save_model(session, "session.json", schema="session-schema.json")
```

In YAML files it's written as a comment on the first line, which editors with
YAML language support use to validate and autocomplete the file:

```yaml
# yaml-language-server: $schema=session-schema.json
animal: mouse01
side: right
duration: 01:15:00
```

In JSON files it's written as the `$schema` key. The schema itself can be
generated with `Session.model_json_schema()`.

## Loading

```python
from tt.io import load_model

session = load_model(Session, "session.yaml")
print(session.duration)  # 1:15:00
print(session.output)  # data (the default)
```

The content of the file is validated against the class, so missing or invalid
fields raise a `pydantic.ValidationError`. A missing file raises a
`FileNotFoundError`. A `$schema` key in a JSON file is ignored, as long as the
model doesn't forbid extra fields.
