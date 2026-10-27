# Signal Studio 1.0 — User guide

## First launch and application settings

Install Python 3.13 (64-bit), run Install Signal Studio.bat on Windows or Install Signal Studio.command on macOS, then use the corresponding start shortcut. See INSTALL.md for the full procedure. Open the gear icon (Application settings) to choose Romanian or English. Language changes immediately and is remembered independently of analysis sessions. Source filenames, numerical values, CSV headers and session identifiers are preserved. The settings dialog also links to installation instructions and CHANGELOG.md.

## Import CSV and select units

Click Import, choose the CSV, then check its layout, voltage channel, time column, voltage column, optional Population column, source time unit and source voltage unit. Automatic detection is a suggestion: verify ambiguous headers. A time waveform contains chronological time/voltage samples. An eye grid contains folded time/voltage bins and their counts; it cannot recover chronological sample order. Negative time and voltage values are supported. The full source is loaded; display zoom does not discard source points.

## Plots, panels and sessions

Choose 1 plot, 2 columns, 2 rows, 3 columns, 3 rows or 1 + 2. Click a plot to activate its settings. Drag splitters to resize; drag a panel handle onto another panel to swap positions. Each plot has independent channels, limits, markers and measurements. Close a plot using X and reopen it from Panels. Plots only / F11 hides settings and tables; F11 or Esc restores them. Save writes a JSON session; Open restores it. Source files must remain accessible at their saved paths.

## CH channels, opacity and overlays

Channels use distinct CH numbers and colours. Select Measured, Simulated or Reference / clock to identify their roles. Check channels and use the overlapping-squares button to overlay them in a panel. Opacity ranges from transparent to opaque; line style and colour are per channel. Clear CH comparison uses transparent single-colour densities. Density / persistence palette displays relative occupancy in several colours. Both modes can reveal spread; a uniform channel colour does not prove zero jitter. Display smoothing does not change raw measurements or source population.

## Scale, zoom, Min, Max and Step

Use the axes icon to enter X and Y Min/Max and tick Step or copy X only, Y only or both from another displayed plot. The editor uses ns and V regardless of displayed units. Step sets ticks/grid; it does not change source sampling. Optional analysis copying also changes the selected UI/clock or voltage analysis settings: read the checkbox before applying. Manual zoom/ranges persist through style changes and redraws. Home / Reset zoom re-enables automatic fitting. Time/div and Voltage/div use ten divisions across their respective range.

## Unit interval UI and clock synchronisation

UI is one data-bit duration: UI = 1 / bit rate for an NRZ stream. Copy the exact UI from your Ansys report when it is available. For example, 2.5e-9 s = 2.5 ns = 2500 ps. In Create Population, paste the value into the UI calculator, select its unit and click Convert and apply UI. Do not confuse full clock period with bit duration; UI per clock period controls that relationship. Keep timestamps unchanged for captures sharing a trigger. Align first edge applies a time offset, not clock recovery.

## Create Population from an Ansys waveform

Export numerical time and voltage from the desired Ansys report. In Create Population, choose this waveform or Use active plot source, check columns and source units, then enter UI. Start with 2 UI — complete window and Automatic — one central eye. Confirm phase offset, discarded capture start and X/Y bin counts. Limit X to actual samples / UI avoids inventing resolution. Include zero-population bins preserves a complete grid. Click Create Population, then Open generated eye.

The output contains Time_s, Voltage_V, Population. Coordinates are bin centres and Population is the number of observed samples in that bin. The generation process verifies the population sum. Keep the CSV together with its .population.json and .population.display.npz sidecars: these preserve UI, presentation and chronological trace information. More bins cannot create additional measurements. Binning aggregates samples; use Lossless Ansys export when preservation of an existing eye grid is required.

## Eye reference zero and comparing amplitudes

Eye centre at 0 translates displayed time. Y reference at 0 V translates the display using the midpoint of estimated logic levels; it does not normalise amplitude. Compare: CH colours + zero-centred sets up an overlay; use common scales to compare both signals. Alignment changes only display positioning unless you explicitly modify a channel offset or analysis settings. Measurements continue to use original data. Marker positions are converted between displayed references and original coordinates.

## Eye measurements and jitter

Configured UI sets the bit interval used for analysis. Eye width is the observed horizontal opening at the configured reference, and eye height is the observed vertical opening at the measurement centre. Logic 0/1 levels estimate the two voltage levels. Eye amplitude is their separation. RMS noise describes the spread of each level. The estimated Q factor combines level separation and level noise; it is not a BER certificate. Histogram X/Y resolution limits precision.

Peak-to-peak jitter is the observed maximum minus minimum edge time or phase for the stated model. RMS jitter is the standard deviation for that model. Histogram jitter is limited by occupied bins and the chosen reference. It is not automatically the same measurement as chronological interval jitter, clock TIE or phase jitter. N/A means unavailable information or an unsuitable model, never zero. The application does not separate random and deterministic jitter or extrapolate total jitter to a target BER from an eye histogram.

## Waveform measurements and timing models

Min/max are voltage extrema; peak-to-peak is max minus min. Mean is the DC component, total RMS includes DC, standard deviation describes AC spread, and crest factor compares peak magnitude with RMS. P5/P95 are percentile levels used for robust two-level estimates. Overshoot and undershoot are relative to these estimated levels.

Select General / no model for amplitude analysis, Clock / periodic for periodic timing, or NRZ data (configured UI) for a bit stream. Edge threshold determines rising/falling crossings. Rise/fall times describe 10–90% / 90–10% transitions where the data supports them. Positive/negative pulse widths describe intervals between adjacent opposite edges. Duty cycle is meaningful for a periodic waveform. Interval jitter measures spread of edge intervals; cycle-to-cycle measures differences between consecutive intervals. Fitted TIE compares clock edges against a fitted periodic reference. These models are not interchangeable.

## Mask presets and observed validation

Enable Show and evaluate mask; choose a protocol reference or Manual / JSON. Check the preset test point, source and conditions. UI, mask width (ps), mask height (mV) and X/Y centre define the mask. Import/export a custom JSON mask if required. PCIe generation alone is insufficient to define every transmitter/receiver test; DDR and Ethernet also depend on device, test point and operating mode. Results describe this mask against the loaded data and are not PCI-SIG, JEDEC or IEEE certification. Display smoothing does not redefine the original mask test data.

## Markers, delta and highlighted regions

Enable Click to add marker, then click in the plot. Disable toolbar pan/zoom if it consumes clicks. Drag markers to move them; rename or delete them in the marker table. Delta compares marker positions. Drag to highlight a region creates a named ROI. Clear regions removes highlights. Source coordinates remain available internally while export tables show marker X/Y in displayed units and references. Font controls adjust axis and marker text independently.

## Image export and clean reports

Click Export for PNG, JPEG, SVG or PDF. Choose white, black, screen or transparent background. JPEG needs an opaque background. Width and height define PNG/JPEG pixels; DPI defines physical print size. JPEG quality controls compression; font scale controls text. SVG/PDF retain vector text/axes/traces, while eye densities remain raster images.

Clean report: plot + external legend + tables puts channel identification and selected-channel measurements on the right, with marker names and X/Y coordinates below. Each panel has an independent checkbox. Choose Essential or Detailed values. The marker table follows exported axes and zero references; measurement tables use original source values and identify the selected channel. Full HD/4K is recommended. Dimensions include every panel. If text or markers do not fit, increase height or reduce font scale. The live plot limits and appearance are restored after export, including save failures.

## CSV converter and point limits

In Ansys converter, choose the original source or Use active plot source, select PCIe, DDR/RAM, Ethernet, USB or Manual, then verify source columns and units. Point count is detected in the background. Complete keeps the selected grid resolution; a smaller maximum groups adjacent eye-grid bins and sums population. The exact output count may be below the limit. This changes grid resolution and is distinct from lossless export. The original file remains untouched. Open result in analysis loads the converted result as another channel.

## Lossless Ansys import on Windows

In Lossless Ansys export, choose the original measured eye grid or the loaded eye channel and a new output folder. Prepare lossless package preserves every grid cell, including zero, without reducing resolution. The package includes original data, the complete tabular output, verification and AEDT scripts. Copy the whole folder onto the Windows computer. In Electronics Desktop 2026 use Tools > Run Script and select IMPORTA_INTEGRAL_LINK.py. Follow the generated GHID_IMPORT.txt for the exact solution/report steps; the grid axes are Time_s, Voltage_V and Population.

LINK preserves data and can defer reading; Ansys post-processing performance still depends on AEDT and the report. This workflow prepares a package locally; it does not remotely run or certify an Ansys installation. Waveforms are not silently folded in this tab. For the complete original capture, select the original oscilloscope export rather than an earlier reduced grid.

## Troubleshooting and diagnostics

Wrong eye shape: verify waveform versus grid interpretation, source time/voltage units, exact UI, phase and full-window settings. Only bands: confirm you have population data or use Create Population on chronological time/voltage. Coarse appearance: inspect original bin/sample resolution and compare Fine traces with Exact cells. N/A: review the timing model and whether the source contains chronological edges. Missing trace detail: keep both Population sidecars beside the CSV.

For startup problems, run the installer again or use .venv/bin/python scripts/setup_env.py --check on macOS/Linux and .venv\Scripts\python.exe scripts\setup_env.py --check on Windows. Never copy a virtual environment between operating systems. See INSTALL.md for step-by-step setup and CHANGELOG.md for version history.
