# Signal Studio

Desktop analysis of waveforms, eye diagrams and S-parameters, with simulation–measurement comparison and Ansys data preparation.

**[Download latest release](https://github.com/andreiezlatan-crypto/Signal-Studio/releases/latest)** · **[Installation](Signal%20Studio/docs/DESKTOP_INSTALL.md)** · **[Developer setup](Signal%20Studio/docs/DEVELOPMENT.md)** · [User guide](Signal%20Studio/docs/USER_GUIDE.en.md) · [Version history](Signal%20Studio/docs/CHANGELOG.md)

Windows x64 · macOS Apple Silicon & Intel · English & Romanian interface

![Signal Studio displaying a waveform and eye diagram](Signal%20Studio/assets/screenshots/workspace.png)

*Application preview using generated demonstration data.*

## Download and install

Open **[the latest release](https://github.com/andreiezlatan-crypto/Signal-Studio/releases/latest)** and expand **Assets** to choose your installer:

| Platform | File to download |
| --- | --- |
| Windows, 64-bit | `SignalStudio-VERSION-windows-x64-setup.exe` |
| macOS, Apple Silicon (M-series) | `SignalStudio-VERSION-macos-arm64.dmg` |
| macOS, Intel | `SignalStudio-VERSION-macos-x64.dmg` |

Replace `VERSION` with the version shown on the release. macOS releases also provide PKG and ZIP alternatives. Native desktop installers include Python and application dependencies.

This repository is **private**. Sign in to a GitHub account with repository access to view releases and download files. Installers become available after the release build finishes successfully. If no release is published yet, check [all releases](https://github.com/andreiezlatan-crypto/Signal-Studio/releases) and [build status](https://github.com/andreiezlatan-crypto/Signal-Studio/actions/workflows/release.yml), or use the [source installation guide](Signal%20Studio/docs/INSTALL.md).

- **Windows:** run the setup EXE and follow the installer. Installation is per user.
- **macOS:** open the DMG and move Signal Studio to Applications. Choose the build matching your Mac's processor.

See [desktop installation and updates](Signal%20Studio/docs/DESKTOP_INSTALL.md) for full instructions. For running the source project, see [Instalare din surse / source setup](Signal%20Studio/docs/INSTALL.md).

## What you can do

| Workflow | Tools |
| --- | --- |
| Waveforms | CSV import, time and voltage units, independent axes, cursors, markers and highlighted regions |
| Eye diagrams | Waveform folding, imported eye populations, clock recovery, persistence, masks and eye measurements |
| S-parameters | Touchstone and CSV import; transmission and reflection traces, dB/phase views, minima, thresholds and custom axis steps |
| Measured vs. simulated | Compare signals prepared in the workspace, preserving their configured UI, clock, intervals, references, units and rendering |
| Presentation | Up to three independent plots, configurable lines, fonts and legends; PNG, JPG, SVG and PDF export |
| Ansys preparation | Integrated converter, Population generation and AEDT import preparation |

Measurements and estimation limits are documented in the [user guide](Signal%20Studio/docs/USER_GUIDE.en.md). Native AEDT workflows require Windows and an Ansys installation.

## Your first analysis

1. Open Signal Studio and import a CSV or Touchstone file. Sample data is available in [`examples/`](Signal%20Studio/examples/).
2. Select a channel and its waveform, eye or S-parameter view.
3. Adjust that plot's units, ranges and appearance in the settings panel.
4. Add markers or highlighted regions, or open **Measured vs. simulated** to compare configured signals.
5. Save a session to continue later, or export a figure for your report.

## Updates and version history

Use **Tools → Application updates** to check for releases and select notification, automatic download or installation at the next launch. **Connect with GitHub** authorizes your invited account through a short code in the browser; credentials can be stored in the operating system credential manager. The repository owner must complete the [one-time GitHub App setup](Signal%20Studio/docs/GITHUB_SIGNIN.md) before distributing a build with browser sign-in enabled.

**Tools → Version history** shows changes inside the app. The same release notes are maintained in the [changelog](Signal%20Studio/docs/CHANGELOG.md).

## For developers

The application is written in Python with PySide6, NumPy, SciPy and Matplotlib. Python **3.13** is the development baseline; dependencies are pinned in `requirements-lock.txt`.

Start with **[Developer setup](Signal%20Studio/docs/DEVELOPMENT.md)** for cloning, Windows/macOS environment setup, VS Code debugging and validation. Read [Contributing](CONTRIBUTING.md) before submitting a change and [Release packaging](Signal%20Studio/docs/RELEASING.md) before publishing a version.

```text
Signal Studio/              Main desktop application
  signalstudio/             Application and numerical analysis
  assets/                   Icons, translations and documentation images
  docs/                     Installation, user guides and changelog
  examples/                 Demonstration inputs and masks
  packaging/                Desktop installers and build tools
  teste/                    Checks grouped by feature
.github/workflows/          Cross-platform release pipeline
.vscode/                    Recommended extensions and debug configurations
```

Additional standalone utilities are kept in [Convertor Ansys](Convertor%20Ansys/) and [Ansys Import Assistant](Ansys%20Import%20Assistant/).
