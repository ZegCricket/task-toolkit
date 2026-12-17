# AGENTS.md

- Always use `pathlib` when dealing with paths
- Never run any git-related commands
- Annotate function parameters and return type, except for `*args` and
  `**kwargs`
- Add comments to the code to clarify what is happening
- When documenting code with docstring, prefer numpy-style
- This project uses `uv` to manage the Python project and `zensical` for
  documentation
  - When running scripts with `uv`, use the command `uv run <script>` instead of
    `uv run python <script>`
- If you need to add a new package, ask first
- Run tests and pre-commit hooks at the end
- Don't add docstrings/comments at the beginning of a file
- When writing tests, add comments explaining what is being tested when needed
- Avoid creating big blocks of code. Add empty lines and comments if needed
- Don't write tests or documentation unless explicitly asked

## Modus operandi

This may not apply to every single case, but these should work as general
guidelines for when code is being modified (new feature added or bug fix):

1. Plan the feature with the user. Each feature is a checkbox in `AGENTS.md`,
   not a full phase.
2. Implement the feature, try to validate it, run tests and precommit hooks.
   It's possible that the tests may fail in this step, but don't change the
   tests. Report the result of the tests to the user and let him validate.
3. After validation or back-and-forth development, the next step is to discuss
   which tests to implement or which documentation to write
4. Update `ROADMAP.md` if a task was completed
