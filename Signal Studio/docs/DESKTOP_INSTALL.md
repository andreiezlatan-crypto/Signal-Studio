# Install Signal Studio

Use this guide for packaged Windows and macOS releases. To work on the code, see [Developer setup](DEVELOPMENT.md). For the source launchers and Romanian instructions, see [INSTALL.md](INSTALL.md).

## Download

1. Sign in to GitHub with an account that has access to this private repository.
2. Open **[Download latest release](https://github.com/andreiezlatan-crypto/Signal-Studio/releases/latest)**.
3. Read that version's notes and expand **Assets**.
4. Download the installer for your platform:

| System | Installer |
| --- | --- |
| Windows x64 | `SignalStudio-VERSION-windows-x64-setup.exe` |
| macOS Apple Silicon | `SignalStudio-VERSION-macos-arm64.dmg` |
| macOS Intel | `SignalStudio-VERSION-macos-x64.dmg` |

`VERSION` is the release number. On macOS, **Apple menu → About This Mac** identifies your chip or processor. PKG and ZIP alternatives may also be supplied.

Native installers bundle Python and dependencies. A package explicitly labeled **bootstrap** prepares its Python environment on first launch and needs Internet access for that setup.

If the release link is unavailable, check that you are signed in with repository access. If no release has been published, check [build status](https://github.com/andreiezlatan-crypto/Signal-Studio/actions/workflows/release.yml) or use [source setup](INSTALL.md). A source-code archive is not a desktop installer.

## Windows

1. Run the setup EXE.
2. Choose the installation location and shortcuts.
3. Launch Signal Studio from the Start menu or the installed shortcut.

The installer uses a per-user installation, normally under `%LOCALAPPDATA%\Programs\Signal Studio`; administrator access is not normally required. Use the x64 installer on a compatible 64-bit Windows system.

## macOS

1. Download the build matching your processor.
2. Open the DMG and drag **Signal Studio.app** to **Applications**.
3. Eject the disk image and launch the installed application.

If a PKG is supplied, follow its installer instead. For a ZIP, extract the app and move it to an application folder before launching it. Automatic replacement requires a writable installation location; `~/Applications` is suitable for a per-user installation.

The current packaging configuration does not include a publisher signing certificate or Apple notarization credentials. Follow the release notes for the specific package and install only artifacts from this repository's releases.

## First launch and analysis

Import a CSV or Touchstone file, select a channel, then choose its view and settings. Set the actual unit interval for waveform-derived eye diagrams. Imported eye population data may already be folded; changing the UI does not reconstruct its original waveform. See the [user guide](USER_GUIDE.en.md) for analysis details and limits.

## Updates for a private repository

Open **Tools → Application updates → Connect with GitHub**. Copy the short code shown by Signal Studio, enter it in the GitHub page opened in your browser, and authorize with the account invited to this repository. No manually created token is needed. The owner must first complete the [one-time GitHub App setup](GITHUB_SIGNIN.md); an unconfigured build shows a setup message.

Credentials can be kept in memory or stored using macOS Keychain / Windows Credential Manager. Expiring device-flow credentials are refreshed automatically. They are not embedded in the installer or saved sessions. The advanced personal-token option remains available for managed installations. See [private-access guidance](RELEASING.md) for token selection.

Choose the update behavior:

- **Notify:** show an available update for review.
- **Download:** download the update automatically.
- **Install at next launch:** prepare the update and apply it through the platform installer/replacement helper.

Downloads are checked against the release's SHA-256 information. Save your session before updating; the application also creates a recovery snapshot during the update flow. **Tools → Version history** and the [changelog](CHANGELOG.md) describe each version.

In the version-history popup, select **Don't show automatically at startup** to suppress it for subsequent launches and future versions. The choice is saved immediately, including when you close the window with its close button. You can still open **Tools → Version history** manually and uncheck the option to restore automatic display for unseen versions. Update checking and update notifications use their own settings.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Release page shows 404 | Sign in and confirm private-repository access; confirm a release has been published |
| No installer in Assets | Check whether the release build completed successfully |
| Wrong macOS build | Match `arm64` to Apple Silicon and `x64` to Intel |
| Update access denied | Check the account, token permissions and repository access |
| Update cannot replace the macOS app | Install to a location writable by your user |
| Source launcher fails | Use the checks and startup log described in [INSTALL.md](INSTALL.md) |

On Windows, uninstall through **Settings → Apps**. On macOS, remove the installed application. Keep or remove your separately saved sessions and exported files as needed.
