from enum import StrEnum

import serial.tools.list_ports
from harp.device import core
from harp.device.client import TransportError
from harp.serial import open_device
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QWidget,
)


class ExplorerType(StrEnum):
    """
    Kind of dialog opened by an `ExplorerWidget`.

    Attributes
    ----------
    DIRECTORY
        Pick an existing directory.
    OPEN_FILE
        Pick an existing file to open.
    SAVE_FILE
        Pick the path of a file to save, which may not exist yet.
    """

    DIRECTORY = "directory"
    OPEN_FILE = "open_file"
    SAVE_FILE = "save_file"


class ExplorerWidget(QWidget):
    """
    Line edit with a "Browse" button that picks a path through a dialog.

    The path can be typed in the line edit, or chosen with the dialog opened
    by the button, which then writes it in the line edit.

    Parameters
    ----------
    *args
        Positional arguments forwarded to `QWidget` (e.g. the parent).
    text : str, optional
        The initial text of the line edit.
    explorer_type : ExplorerType, optional
        The kind of dialog opened by the button. Defaults to picking a
        directory.
    **kwargs
        Keyword arguments forwarded to `QWidget`.

    Attributes
    ----------
    line : QLineEdit
        The line edit holding the path. Read the path with `line.text()`.
    button : QPushButton
        The button that opens the dialog.
    """

    def __init__(
        self,
        *args,
        text: str = "",
        explorer_type: ExplorerType = ExplorerType.DIRECTORY,
        **kwargs,
    ) -> None:
        super().__init__(*args, **kwargs)
        self._type = explorer_type

        # Line edit and button side by side, without extra margins, so the
        # widget lines up with other widgets in a form
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)

        self.line = QLineEdit(self, text=text)
        layout.addWidget(self.line)

        self.button = QPushButton("Browse", parent=self)
        self.button.clicked.connect(self.browse)
        layout.addWidget(self.button)

        self.setLayout(layout)

    def browse(self) -> None:
        """
        Opens the dialog and writes the chosen path in the line edit.

        Called when the "Browse" button is clicked.
        """
        # Open the dialog that matches the explorer type. The file dialogs
        # return a (path, filter) tuple, so only the path is kept
        match self._type:
            case ExplorerType.DIRECTORY:
                entry = QFileDialog.getExistingDirectory(caption="Pick Directory")
            case ExplorerType.OPEN_FILE:
                entry = QFileDialog.getOpenFileName(caption="Pick File")[0]
            case ExplorerType.SAVE_FILE:
                entry = QFileDialog.getSaveFileName(caption="Pick File")[0]

        # A cancelled dialog returns an empty string
        self.line.setText(entry)


class SerialComboBox(QComboBox):
    """
    Combo box listing the serial ports, to pick the port of a Harp device.

    The list holds the serial ports found on the computer followed by a
    "Refresh" entry, which reloads the list. No port is selected at the start,
    so the placeholder text is shown.

    When a port is chosen, the widget opens it and reads the Harp `WhoAmI`
    register. If the port isn't a Harp device, or the device isn't the
    expected one, a warning is shown and the selection is cleared.

    Parameters
    ----------
    parent : QWidget | None
        The parent widget.
    device_id : int
        The `WhoAmI` value of the expected Harp device.
    device_name : str
        The name of the expected device, shown in the warning when another
        device is connected to the chosen port.
    placeholder_text : str, optional
        The text shown when no port is selected.
    value : str | None, optional
        The port selected at the start (e.g. from a saved configuration). It
        isn't checked: only ports chosen afterwards are.

    Attributes
    ----------
    device_id : int
        The `WhoAmI` value of the expected Harp device.
    device : str
        The name of the expected device.
    """

    def __init__(
        self,
        parent: QWidget | None,
        device_id: int,
        device_name: str,
        placeholder_text: str = "COMx",
        *,
        value: str | None = None,
    ) -> None:
        super().__init__(parent)

        self.device_id = device_id
        self.device = device_name
        self.setPlaceholderText(placeholder_text)
        self.addItems(self.get_ports())
        if value is not None:
            self.setCurrentText(value)

        # Connected last, so the initial items and value aren't checked
        self.currentTextChanged.connect(self.connect_device)

    def get_ports(self) -> list[str]:
        """
        Lists the serial ports found on the computer.

        Returns
        -------
        list[str]
            The port names (e.g. `COM3` or `/dev/ttyUSB0`), followed by the
            "Refresh" entry.
        """
        ports = [port.device for port in serial.tools.list_ports.comports()]
        ports.append("Refresh")

        return ports

    def connect_device(self, text: str) -> None:
        """
        Checks that the chosen port is connected to the expected Harp device.

        Called whenever the selected text changes. Choosing "Refresh" (or
        clearing the selection) reloads the list of ports instead.

        Parameters
        ----------
        text : str
            The selected text: a port name, "Refresh" or an empty string.
        """
        # "Refresh" and an empty selection reload the list, with no port
        # selected
        if text == "Refresh" or text == "":
            self.setCurrentIndex(-1)
            self.clear()
            self.addItems(self.get_ports())
            return

        # Read the WhoAmI register; a port that doesn't answer as a Harp
        # device raises a TransportError
        try:
            with open_device(port=text) as device:
                device_id = device.read(core.WhoAmI).payload
        except TransportError:
            self.setCurrentIndex(-1)
            QMessageBox.warning(self, "Warning", "This is not a Harp device.")
            return

        # A Harp device, but not the expected one
        if device_id != self.device_id:
            self.setCurrentIndex(-1)
            QMessageBox.warning(self, "Warning", f"This is not a {self.device}.")


class ResolutionWidget(QWidget):
    """
    Pair of spin boxes to enter a screen resolution (width x height).

    Parameters
    ----------
    *args
        Positional arguments forwarded to `QWidget` (e.g. the parent).
    width : int, optional
        The initial width, in pixels.
    height : int, optional
        The initial height, in pixels.
    **kwargs
        Keyword arguments forwarded to `QWidget`.

    Attributes
    ----------
    width_sb : QSpinBox
        The spin box holding the width (up to 9999).
    height_sb : QSpinBox
        The spin box holding the height (up to 9999).
    """

    def __init__(
        self,
        *args,
        width: int = 1440,
        height: int = 1080,
        **kwargs,
    ) -> None:
        super().__init__(*args, **kwargs)

        # Width, "x" and height side by side, without extra margins
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)

        self.width_sb = QSpinBox(self, maximum=9999, value=width)
        layout.addWidget(self.width_sb)

        separator = QLabel("x")
        layout.addWidget(separator)

        self.height_sb = QSpinBox(self, maximum=9999, value=height)
        layout.addWidget(self.height_sb)

        self.setLayout(layout)

    def get_resolution(self) -> str:
        """
        Returns the resolution entered in the spin boxes.

        Returns
        -------
        str
            The resolution as `"WIDTHxHEIGHT"`, e.g. `"1440x1080"`.
        """
        return f"{self.width_sb.value()}x{self.height_sb.value()}"
