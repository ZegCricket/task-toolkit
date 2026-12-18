# GUI widgets

`tt.gui` has small PySide6 widgets that come up in most task launchers:

- `ExplorerWidget`: a line edit with a "Browse" button to pick a directory or a
  file
- `SerialComboBox`: a combo box to pick the serial port of a Harp device, which
  checks that the expected device is connected to it
- `ResolutionWidget`: two spin boxes to enter a screen resolution

## Example

A launcher window that uses all three widgets:

```python
import sys

from PySide6.QtWidgets import (
    QApplication,
    QFormLayout,
    QPushButton,
    QWidget,
)

from tt.gui import ExplorerType, ExplorerWidget, ResolutionWidget, SerialComboBox


class Launcher(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Task launcher")

        self.output = ExplorerWidget(self, text="data")
        self.workflow = ExplorerWidget(self, explorer_type=ExplorerType.OPEN_FILE)
        self.behavior = SerialComboBox(
            self,
            device_id=1216,  # the WhoAmI of the expected Harp device
            device_name="Harp Behavior board",
        )
        self.resolution = ResolutionWidget(self, width=1920, height=1080)

        start = QPushButton("Start", self)
        start.clicked.connect(self.start)

        layout = QFormLayout(self)
        layout.addRow("Output folder", self.output)
        layout.addRow("Workflow", self.workflow)
        layout.addRow("Behavior port", self.behavior)
        layout.addRow("Screen resolution", self.resolution)
        layout.addRow(start)

    def start(self) -> None:
        print("Output folder:", self.output.line.text())
        print("Workflow:", self.workflow.line.text())
        print("Behavior port:", self.behavior.currentText())
        print("Resolution:", self.resolution.get_resolution())


app = QApplication(sys.argv)
launcher = Launcher()
launcher.show()
app.exec()
```

## ExplorerWidget

The path can be typed, or picked with the dialog opened by "Browse", which
writes it in the line edit. Read it with `widget.line.text()`. The kind of
dialog is set with `explorer_type`:

- `ExplorerType.DIRECTORY` (default): an existing directory
- `ExplorerType.OPEN_FILE`: an existing file
- `ExplorerType.SAVE_FILE`: a file to save, which may not exist yet

## SerialComboBox

The list holds the serial ports found on the computer, followed by a
"Refresh" entry that reloads it. No port is selected at the start, so the
placeholder text (`COMx` by default) is shown.

When a port is chosen, the widget opens it and reads the Harp `WhoAmI`
register:

- If the port doesn't answer as a Harp device, it warns "This is not a Harp
  device." and clears the selection.
- If the `WhoAmI` isn't `device_id`, it warns "This is not a
  `device_name`." and clears the selection.

A port passed with `value` (e.g. from a saved configuration) is selected at the
start without being checked. Read the chosen port with `currentText()`.

## ResolutionWidget

Two spin boxes (up to 9999 each) for the width and the height.
`get_resolution()` returns the resolution as a string such as `"1920x1080"`.
