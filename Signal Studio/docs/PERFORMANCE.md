# Startup, import performance and crash diagnostics

## Changes in 1.22.6

Previously, deciding whether an imported CSV contained S-parameters called the full S-parameter reader. For a waveform file, that reader created copies of its entire text, lists of rows and numeric arrays before discovering there were no S-parameter columns. The file picker did this on the GUI thread, and the import worker repeated it.

Detection now reads a bounded header. Normal waveform and eye files do not enter the S-parameter numeric parser. Accepted S-parameter CSV rows are streamed into a numeric buffer, with an explicit port-count limit. No waveform samples are discarded or converted to lower precision.

`scipy.signal` is loaded when a PLL or eye-window correlation actually needs it. Repeated appearance events on already styled controls no longer request a full styling pass. Pure stylesheet transformations are cached. The workspace still supports its three independent plots and settings.

## Local measurements and their scope

Reference source: commit `279a28c` (1.22.5). Measurements used separate Python processes on this Mac; they are not frozen Windows installer results.

| Check | Before | After |
| --- | --- | --- |
| Detecting a generated 300,000-row waveform CSV, 4,919,527 bytes: peak process RSS | 183.7 MiB | 29.0 MiB |
| Same detection: elapsed time, excluding interpreter/library startup | 0.215 s | 0.00036 s |
| Source startup under cProfile: imports, workspace construction and first UI events | 5.69 s | 3.31 s |

These are individual local runs, subject to OS caching and profiler overhead. The memory numbers describe the detection process, not total application memory after loading a measurement. They do not establish the cause of every crash reported on Windows or macOS.

The source startup profile can be rerun from the application directory:

```sh
QT_QPA_PLATFORM=offscreen .venv/bin/python -m teste.performanta.profile_startup --label after
```

On Windows, set `QT_QPA_PLATFORM=offscreen` and use `.venv\Scripts\python.exe`. Reports are written under `teste/rezultate/performanta/`. Windows/macOS native CI smoke-test JSON also records the Python startup stages; this excludes work performed by the OS or PyInstaller bootloader before the Python entry point.

## Logs for an actual crash or slow startup

Open **Tools → Open application logs**. Default locations:

| Platform | Directory |
| --- | --- |
| Windows | `%LOCALAPPDATA%\SignalStudio\logs` |
| macOS | `~/Library/Logs/SignalStudio` |

- `startup.log`: Python entry, import/build/first-event-loop timings, uncaught Python/worker exceptions and caught import failures. Rotated locally to keep its size bounded.
- `fatal-crash.log`: Python stacks captured by `faulthandler` for supported fatal errors. A system memory kill, a failure before Python starts, or some native faults may leave no usable trace here.

Logs stay local and are not uploaded automatically. If the installed app still closes unexpectedly, include its version, the last relevant log lines, file size/sample count and the action that triggered it. Native Windows crash events may additionally require Windows Event Viewer.

Matplotlib uses a stable per-user cache location and reuses existing font-cache files during migration. A first launch without a compatible cache can still need a one-time font scan. Existing `MPLCONFIGDIR` and thread-limit environment overrides are respected. `SIGNAL_STUDIO_LOG_DIR` selects a different log folder for managed or test environments.

## Checks

The release pipeline runs `python -m unittest discover -s teste/performanta -p "test_*.py"` as well as the updater suite. Regression coverage includes bounded CSV detection, streamed S-parameter values/direction, delayed scipy.signal import, persistent crash logging and appearance changes. Real GUI checks additionally exercise multi-plot isolation, session recovery, S-parameter controls and exports. The native executable smoke-test also runs a small PLL calculation after the window check, verifying that the deferred scientific dependency is present in the packaged app.
