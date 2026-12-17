from pathlib import Path

from zensical.extensions.macros import MacroEnv

# GitHub alert markers and the zensical admonition headers they map to
ADMONITIONS = {
    "> [!NOTE]": "!!! note",
    "> [!TIP]": "!!! tip",
    "> [!IMPORTANT]": '!!! info "Important"',
    "> [!WARNING]": "!!! warning",
    "> [!CAUTION]": '!!! failure "Caution"',
}


def define_env(env: MacroEnv) -> None:
    """
    Registers the macros used by the docs pages.

    Zensical's macros extension calls this function when it loads this module
    (configured with `module_name = "docs/macros"` in `zensical.toml`).

    Parameters
    ----------
    env : MacroEnv
        The macros environment in which the macros are registered.
    """

    @env.macro
    def show_readme(filepath: str) -> str:
        """
        Returns the content of a README, ready to be included in a docs page.

        Parameters
        ----------
        filepath : str
            The path to the README, relative to the project root.

        Returns
        -------
        str
            The README content, with GitHub alerts converted to admonitions.
        """
        return convert_admonitions(Path(filepath).read_text(encoding="utf-8"))


def convert_admonitions(text: str) -> str:
    """
    Converts GitHub alerts (e.g. `> [!NOTE]`) to zensical admonitions.

    Parameters
    ----------
    text : str
        The Markdown text containing GitHub alerts.

    Returns
    -------
    str
        The same text, with every GitHub alert replaced by an admonition.
    """
    lines = text.splitlines()

    # Whether the current line is inside an alert block
    admonition = False
    # Indexes where an empty line must be inserted after an admonition header
    indexes = []

    for i, line in enumerate(lines):
        header = next(
            (value for key, value in ADMONITIONS.items() if line.startswith(key)),
            None,
        )

        if header is not None:
            # Start of an alert: replace the marker with the admonition header
            admonition = True
            lines[i] = header
            indexes.append(i + 1)
        elif admonition and line.startswith(">"):
            # Alert body: remove the "> " prefix and indent the line instead
            lines[i] = "\t" + line[2:]
        elif admonition:
            # The first line without ">" closes the alert
            admonition = False

    # Insert the empty lines from the end, so earlier indexes stay valid
    for i in reversed(indexes):
        lines.insert(i, "")

    return "\n".join(lines)
