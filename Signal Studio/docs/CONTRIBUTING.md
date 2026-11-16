# Development

For cloning, environment installation, VS Code debugging and platform-specific commands, start with [Developer setup](DEVELOPMENT.md). This page records engineering conventions for changes to the application.

1. Prepare the local environment using the root Start launcher or [INSTALL.md](INSTALL.md). Use `.venv/bin/python` on macOS/Linux and `.venv\Scripts\python.exe` on Windows.
2. Production code is the `signalstudio` package. Use relative imports internally and `from signalstudio...` in tests/utilities. Shared resource paths live in `signalstudio/paths.py`; do not depend on the working directory.
3. Keep numerical processing separate from presentation. Original samples remain float64; do not alter them to improve a picture or fit a reference result. Source samples in the UI are immutable snapshots; reimport replaces them and invalidates cached analysis.
4. Put tests in `teste/<category>/`, artifacts in `teste/rezultate/<category>/`, and temporary data in `tempfile`. Run checks as modules from the project root. Unit suite: `.venv/bin/python -m unittest discover -s teste -p 'test_*.py'`. GUI example: `QT_QPA_PLATFORM=offscreen .venv/bin/python -m teste.interfata.check_workspace`.
5. `scripts/start.py` and `setup_env.py` must remain standard-library-only before dependency installation. Warm startup must not run pip installation when the locked environment is complete. Keep setup locking, safe backups and failure handling covered by tests.
6. Retain weighted-statistics semantics and check chunk boundaries, nonfinite/zero weights and full point counts. Cache only immutable inputs/derived numbers, include all measurement settings, and release ownership when channels disappear. Hidden panels defer automatic work; explicit snapshots/exports must flush pending plots without changing manual axes.
7. Translations are in `assets/languages/en.json`; use `LocalizedComboBox` for stable internal values. Do not translate filenames, numbers or persistent keys. Icons are defined in `signalstudio/studio_theme.py`.
8. Update `docs/CHANGELOG.md`, `signalstudio/version.py`, the README and relevant guides. Ship `signalstudio/` (including `aedt_lossless/`), `assets/`, `docs/`, `examples/`, `scripts/`, the two Start files and both requirements files. Exclude `.venv/`, `runtime/`, Python caches and test output from distributable copies.

The clean-start integration check downloads real packages into a temporary sandbox: `.venv/bin/python -m teste.pornire.check_clean_start`. It is separate from unit tests. The real-data memory profile is `.venv/bin/python -m teste.performanta.profile_memory` and requires the optional local WRITE data.

Document macOS, native Windows and native AEDT validation separately; mocks and prepared packages do not establish a successful native Windows/AEDT run.

For updater or packaging changes, also run the exact discovery scope used by GitHub Actions from the application directory: `QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s teste/actualizari -p "test_*.py"` (on Windows, set `QT_QPA_PLATFORM` and use `.venv\Scripts\python.exe`). This loads test modules differently from full-suite discovery. Use absolute `teste.actualizari...` imports for shared test helpers so both entry points work.
