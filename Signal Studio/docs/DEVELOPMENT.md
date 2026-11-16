# Developer setup

This guide covers cloning Signal Studio, installing its development environment and running checks. For the packaged application, see [Desktop installation](DESKTOP_INSTALL.md).

## Requirements

- A GitHub account with access to this private repository, and Git authenticated with that account.
- Windows x64 or macOS Apple Silicon / Intel.
- Internet access for the initial dependency installation.
- **Python 3.13, 64-bit**, for the development baseline. Source launchers also accept Python 3.12–3.14 and can prepare a private Python 3.13 if necessary.
- Optional: Visual Studio Code with the Python and Python Debugger extensions.

The numerical and GUI dependencies are pinned in `requirements-lock.txt`. Use a project-local environment; do not install them into the system Python.

## Clone the repository

```sh
git clone https://github.com/andreiezlatan-crypto/Signal-Studio.git
cd "Signal-Studio/Signal Studio"
```

Run the following setup commands from **the inner `Signal Studio` directory**, which contains `signalstudio/`, the Start launchers and the requirements files. Do not copy an existing `.venv` or `runtime` folder from another computer.

## Option A: automatic setup

The launchers prepare an isolated environment, install the locked dependencies and validate imports.

### macOS

```sh
./"Start Signal Studio.command" --setup-only
.venv/bin/python -m signalstudio
```

### Windows — PowerShell

```powershell
& '.\Start Signal Studio.bat' --setup-only
& '.\.venv\Scripts\python.exe' -m signalstudio
```

Setup logs are written to `runtime/logs/startup.log`. Use the Start launcher's `--check` option to diagnose the environment or `--repair --setup-only` to reinstall its locked dependencies. See [INSTALL.md](INSTALL.md) for the bootstrap behavior and offline startup details.

## Option B: manual Python environment

Use this route when you already maintain a Python 3.13 installation.

### macOS

```sh
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
.venv/bin/python -m pip check
.venv/bin/python -m signalstudio
```

### Windows — PowerShell

```powershell
py -3.13 -m venv .venv
& '.\.venv\Scripts\python.exe' -m pip install -r requirements-lock.txt
& '.\.venv\Scripts\python.exe' -m pip check
& '.\.venv\Scripts\python.exe' -m signalstudio
```

These commands invoke the environment's interpreter directly; shell activation is optional. If `py` is unavailable, use the full path to your Python 3.13 executable.

## Visual Studio Code

1. Open the **repository root**, the folder containing `.github/` and `Signal Studio/`.
2. Install the workspace's recommended extensions when prompted.
3. Run **Python: Select Interpreter** and select:
   - macOS: `Signal Studio/.venv/bin/python`
   - Windows: `Signal Studio/.venv/Scripts/python.exe`
4. In **Run and Debug**, choose **Signal Studio** and press **F5**.

The committed debug configuration sets the working directory to the inner application folder. **Signal Studio — GUI smoke test** runs the desktop entry point with `--self-test`; it opens and closes a short diagnostic session. The configuration uses the interpreter you selected rather than a machine-specific absolute path.

## Development workflow

Create a focused branch from `main`:

```sh
git switch -c feature/describe-your-change
```

Keep numerical analysis separate from presentation. Do not change source samples to make a comparison look better. Read the [engineering conventions](CONTRIBUTING.md) for caching, translations, imports and distribution requirements.

Changes on `main` can start the release workflow when application files change. An unpublished application version can be packaged and published; coordinate release changes using [RELEASING.md](RELEASING.md).

## Validation

Run checks from the inner application directory. Run the checks relevant to your change, and inspect the real GUI for layout or interaction changes.

### Unit suite

macOS:

```sh
QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s teste -p 'test_*.py'
```

Windows — PowerShell:

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
& '.\.venv\Scripts\python.exe' -m unittest discover -s teste -p 'test_*.py'
Remove-Item Env:QT_QPA_PLATFORM
```

### Focused GUI checks

For example, on macOS:

```sh
QT_QPA_PLATFORM=offscreen .venv/bin/python -m teste.comparatie_eye.check_configured
QT_QPA_PLATFORM=offscreen .venv/bin/python -m teste.actualizari.check_gui
QT_QPA_PLATFORM=offscreen .venv/bin/python -m teste.actualizari.check_signin_gui
```

On Windows, set `QT_QPA_PLATFORM` as above and invoke the same modules with `.venv\Scripts\python.exe`. Remove the offscreen setting when checking actual window behavior. Offscreen checks do not establish that native installers, platform dialogs or AEDT integration work on the target system.

Keep checks in `teste/<category>/`, generated results in `teste/rezultate/<category>/`, and temporary data in `tempfile`. Some integration checks download packages or require optional local measurement inputs; their requirements are documented in [engineering conventions](CONTRIBUTING.md).

## Code map

| Location | Responsibility |
| --- | --- |
| `signalstudio/__main__.py` | Application entry point |
| `signalstudio/signal_studio.py` | Analysis panel and plot controls |
| `signalstudio/studio_workspace.py` | Workspace, multiple plots and integrated tools |
| `signalstudio/analysis_core.py` | Signal data and numerical analysis |
| `signalstudio/paths.py` | Shared resource locations |
| `assets/languages/` | Interface translations |
| `examples/` | Demonstration inputs and masks |
| `scripts/` | Environment setup and diagnostics |
| `packaging/` | Native desktop builds and installers |
| `teste/` | Checks grouped by feature |

## Build and release

Native installers must be built on the target operating system. The release workflow uses Python 3.13 and PyInstaller 6.22.3; the Windows installer additionally uses Inno Setup 6. You do not need these packaging tools to run or develop the source application.

Follow [RELEASING.md](RELEASING.md) for local build commands, signing limitations, artifact names, GitHub Actions and publication. For a new application version, update `signalstudio/version.py`, `docs/CHANGELOG.md`, the application README and the relevant guides together. A successful source run does not establish a successful native Windows or macOS installer test.

Browser sign-in uses a registered GitHub App. Follow [one-time GitHub sign-in setup](GITHUB_SIGNIN.md) and configure its public Client ID in `assets/github_app.json` before distributing a release with this feature. Local protocol/UI checks mock GitHub and the OS credential store; they do not prove real account authorization.
