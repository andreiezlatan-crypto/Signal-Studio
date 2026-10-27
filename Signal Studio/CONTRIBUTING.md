# Development

1. Install the dependencies using INSTALL.md. Use the project's `.venv` interpreter.
2. Keep numerical processing separate from presentation. Never alter raw measurements solely to improve a plot's appearance.
3. Add relevant regression checks in `teste/<category>/`. Write screenshots/reports to `teste/rezultate/<category>/`; use `tempfile` for temporary data. Run GUI checks as modules from the project root.
4. Run `.venv/bin/python -m unittest discover -s teste -p 'test_*.py'` and the GUI checks relevant to the change. For headless Qt set `QT_QPA_PLATFORM=offscreen`. On Windows use `.venv\Scripts\python.exe`.
5. UI translations live in `assets/languages/en.json`. Use `LocalizedComboBox` for display translation: canonical values and signals must remain unchanged. Never translate user filenames, numeric values or persistent identifiers. Use `tr()` for Matplotlib text. Update both user guides when workflows change.
6. Icons are vector paths in `studio_theme.py`; prefer a distinct semantic symbol over reusing the settings icon.
7. Update CHANGELOG.md and version.py for a release. Verify installation on a clean target OS, exclude `.venv`, caches and test output, and include assets/, docs/, scripts/, examples/ and aedt_lossless/ in the distribution.

The repository does not automatically publish, upload data or connect to Ansys. Document native Windows/AEDT checks separately from local package preparation tests.
