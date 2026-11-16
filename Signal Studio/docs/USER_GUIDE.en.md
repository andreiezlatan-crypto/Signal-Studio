**Bathtub display 1.7.1:** Solid observations and dashed model previews are distinct. Failed diagnostics remain failed; exploratory predictions do not validate the BER target. End markers and shaded regions explain missing observations and below-axis values. Observed-only mode remains available.

**Internal BER measurements:** The BER dialog now includes a Measurements / quality tab and optional gated asymmetric tail extrapolation. Target opening and optimum sampling time are conditional model results; no external application is required.

**BER update 1.7.0:** Automatic setup is now the default; no manual RJ/DJ entry is required. Both edges share one plot. Searchable BER help is available via the Help button or F1. See [the current BER guide](BER_ANALYSIS.md) for model limits and Ansys references.

# Signal Studio 1.4.0 — User guide

## One-click startup and project layout

Double-click Start Signal Studio.command on macOS or Start Signal Studio.bat on Windows. First startup prepares an isolated .venv and installs requirements-lock.txt. A compatible existing 64-bit Python 3.12–3.14 may be reused; otherwise the launcher downloads a private Python 3.13 using uv. Initial downloads require internet. Later complete-environment starts check installed versions without reinstalling packages or contacting the package index. --check runs diagnostics, --setup-only prepares the environment, and --repair reinstalls dependencies. Logs are in runtime/logs/startup.log.

Production code is in signalstudio/, documentation in docs/, utilities in scripts/, examples/masks in examples/ and grouped checks in teste/. runtime/ and .venv/ are machine-specific generated folders. Exclude them when moving to another OS; an incompatible environment is backed up before recreation. See [INSTALL.md](INSTALL.md). Legacy startup shortcuts are under scripts/legacy/.

## Memory and deferred rendering

All original points remain float64. Unit weights use a broadcast view backed by one scalar; large statistics use bounded temporary chunks, while imported time/voltage may share one numeric buffer. Source verification caches use weak ownership: deleting the last channel releases the original waveform. Hidden panels/tabs defer rendering and release folded-point caches. Explicit saves/exports flush required plots for coherent snapshots. Manual axes remain intact. Font/zoom redraws reuse waveform analysis; measurement settings or replacement data invalidate it. Chronological viewport selection uses slices and boundary neighbours for line continuity.

On the supplied 8,388,576-point WRITE export, isolated import + statistics peak RSS fell from about 704 MiB to 251 MiB with numerically equivalent statistics. This is a component measurement, not total GUI RAM; see teste/rezultate/performanta/. Initial setup with a private Python and all dependencies, actual GUI startup and a subsequent package-index-disabled startup were verified on macOS. Native Windows execution is separately unverified in this environment.

## Select table rows, hide N/A and set independent fonts

Open Fonts and table content using the table icon in a plot header, Appearance, or Table settings in the full characteristics panel. Hide N/A values is enabled by default; uncheck it to inspect unavailable measurements. Zero and false flags remain valid. Custom table rows opens a searchable checklist, including available metadata and ROI values. Uncheck custom selection to show all eligible rows; an empty custom selection shows no measurement rows.

Set X axis, Y axis, legend and marker fonts independently in points. Table text has its own pixel size; 0 follows the interface font. Large labels wrap and table rows resize to fit. Click Apply. Changes apply to the active plot's compact table and detailed measurement tables, with the table font also used in the marker editor. Save the session to retain each plot's choices and font sizes. Hiding a row does not delete its measurement or change source data or plot limits.

Export offers separate final X/Y pixel sizes and its own table-content/N/A options. Its defaults preserve older shared-axis-font settings. On-screen row filters do not silently change the exported table; choose export measurements in Export when required.

## Measurement interpolation: PCHIP or linear

Under Synchronisation, Eye measurement interpolation selects Linear (compatibility) or PCHIP (no overshoot). New plots default to PCHIP when verified original samples are available; older sessions without this field retain linear interpolation. The setting is independent of display smoothing and is saved per plot. It applies to crossing times, minimum vertical opening at measurement instants and 20–80% transition times. Voltage means/noise still use the original 40–60% UI samples; no point is discarded or smoothed.

Local PCHIP is checked against SciPy on nonuniform grids, two/three-point cases and boundary segments. It preserves monotonicity without overshoot and avoids allocating coefficients for an entire multimillion-point spline. Exact candidate-segment indexing speeds crossing searches without removing any eligible edge. Gaps longer than one UI are not interpolated; observed endpoint samples remain valid. The histogram centre uses an arithmetic mean after phase unwrapping; circular statistics only choose the unwrap branch.

Interpolation remains a model of the exported samples. It cannot recover unpublished AEDT histograms or missing native samples, and does not establish exact AEDT equivalence. On WRITE the RMS timing estimate changes from about 25.518 ps (linear) to 25.733 ps (PCHIP), compared with AEDT 25.8 ps. All 13 parameters on WRITE and READ, including residual P2P differences and timings, are in `teste/rezultate/masuratori_ansys/optimisation/`. Reproduce with `python -m teste.masuratori_ansys.optimisations_interpolation` when the original user files are available.

Reference: [SciPy PCHIP method and shape-preservation guarantees](https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.PchipInterpolator.html).

## Comparing measurements with AEDT

Eye tables now lead with the same 13 names and order as AEDT: EyeLevelZero, EyeLevelOne, EyeAmplitude, EyeHeight, EyeSignalToNoise, EyeOpeningFactor, EyeWidth, EyeJitterP2P, EyeJitterRMS, EyeRiseTime, EyeFallTime, MinEyeWidth, MinEyeHeight. The Fonts and table content dialog offers an Ansys preset selecting exactly those rows, including unavailable values; click Apply. Custom row filters remain per plot.

EyeHeight is the statistical 3-sigma opening; MinEyeHeight is the minimum vertical opening. EyeWidth and MinEyeWidth likewise have different definitions. General waveform RMS and voltage P2P follow the eye table rather than appearing first. Exports and the full characteristics panel use the same canonical names. The 13 values use explicit axis units (by default V/ns) with six decimals, avoiding automatic switches to mV/ps when comparing with AEDT; internal SI values are unchanged.

Normal background import searches for the original chronological waveform referenced by Population metadata, also checking its folder and parent for a portable copy. It is accepted only after reproducing every native Population cell. New Population metadata also records the original SHA256 and import options. Missing, modified or incompatible originals never silently replace measurements. Original-source analysis avoids Population timing/voltage quantisation and counts all original samples in the central 40–60% of every UI, pooling both bit parities. Minimum height is interpolated at each measurement instant; crossings use linear interpolation without display smoothing. The existing grid remains the graph source.

Automatic eye references use the intersection of mean rising/falling phase curves and the UI centre. This independent NRZ estimator is not AEDT's private refinement algorithm. Uncheck Automatic eye references to retain manual Vref and measurement point. New sessions save this flag; older sessions retain their manual references. Plot limits, fonts, rendering and export do not change numerical results.

When an original is unavailable, histogram estimates remain labelled by their method. Bin-gap openings approximate minimum openings; insufficient timing resolution remains unavailable. Population preserves contribution counts, not within-cell coordinates or edge order.

Residual differences remain explicit: exact-threshold crossing P2P is not necessarily the same estimator as AEDT's finite horizontal-strip histogram. An AEYEPROBE plot CSV does not include that internal histogram or all measurement settings. On the supplied WRITE case, MinEyeHeight is 0.968209 V versus AEDT 0.9647 V; EyeWidth is 2.346893 ns versus 2.3452 ns. The complete READ/WRITE comparison includes every residual, not only improved values, in `teste/rezultate/masuratori_ansys/final/`.

For native audit on Windows: display Add All Eye Measurements in AEDT, then run `scripts/export_aedt_eye_reference.py` with Tools > Run Script. It requires no external Python packages and exports existing Legend tables and available properties to a unique folder beside the project. It neither runs a simulation nor edits/saves reports. Property failures are recorded, not guessed. Its API contract is tested with mocks; native AEDT execution has not been validated from this macOS environment.

References: [AEDT eye measurements](https://ansyshelp.ansys.com/public/Views/Secured/Electronics/v261/en/Subsystems/Circuit/Content/Circuit/EyeMeasurements2DandCircuit.htm), [native Legend export API](https://aedt.docs.pyansys.com/version/stable/API/visualization/_autosummary/ansys.aedt.core.visualization.report.standard.Standard.export_table_to_file.html).

## Extract one eye from a multi-eye histogram

Select the measured eye grid, then View → Crop one eye / X interval. Automatic detection proposes one repetition of the histogram image; you can edit source X minimum/maximum in ns. This is a geometric period, not proof of the physical bit UI. Confirm source units and the actual UI independently before comparison with a simulation.

Save to a separate CSV. The operation preserves the selected native voltage rows and population values; optional centring translates time without scaling it. The original complete source is retained. A .eye-window.json sidecar records bounds, selected/excluded population and source/output SHA256 checksums. Keep it beside the CSV for automatic display bounds on reimport. It does not change the configured analysis UI. The optional Open result action disables eye overlay and fits the new window; use Home if importing into an existing manual view.

Cropping an accumulated histogram does not shorten acquisition duration, remove accumulated jitter, recover chronological order or improve native resolution. If you need another acquisition interval or clock recovery, use the chronological waveform and a confirmed data/clock relationship. Never stretch the time axis just to make two eyes match.

## Appearance, themes and readable controls

Application settings offers Original blue, White and Black themes. Plot background can follow the interface or use its own theme. Choose the interface font family, text size (10–20 px), icon size (14–28 px) and compact controls. Compact, Comfort and Presentation presets provide starting points; Reset appearance restores the default blue setup. These are persistent global preferences, independent of analysis sessions.

The settings panel has one scroll area with collapsible sections. Search remains fixed above it; Ctrl+K opens search for the active plot. Expand/Collapse controls change section visibility. Clearing search restores the previous expanded sections. Right-click a plot for Fit all, Fit X only, Fit Y only, shared scales and Export. Each plot also has independent title and legend font sizes saved in its session.

Grid choices are full, major only, zero cross and hidden, with an intensity control. A zero cross draws reference lines at X=0 and Y=0; these are display guides, not measured crossings. Tick step presets in the scale editor include 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2, 2.5, 5 and 10 in ns/V. Automatic step is 0. Limits and raw samples remain unchanged when changing tick spacing or appearance.

## Custom report content, font sizes and preview

In Export choose Custom measurements, then Choose measurements. Search the grouped list and select exactly the rows required; Hide N/A values is optional. The table uses original measurements of the selected channel. Customise legend text selects CH identifier, signal name, role, rendering mode and opacity. Choose legend channels filters legend entries only; all plotted channels remain drawn.

Set explicit final pixel sizes for axes/ticks, title, legend, graph marker labels and tables. A value of 0 uses automatic sizing. Percentage font scaling applies to automatic fonts; explicit pixel sizes remain independent of export DPI. Table font controls the measurement table and marker list. Adjust Right panel width between 22 and 50 percent when labels need more space.

Large text sets a 2560 x 1440 report; 4K publication sets 3840 x 2160 with larger text. Preview renders the actual export without asking for a destination file. Switch between fit, 50%, actual size (100%) and 200% to judge readability. Large content must still fit: increase image height/panel width, reduce text or choose fewer measurements if needed. Temporary files are removed and the live graph's legend, font sizes, data and manual limits are restored after preview/export, including failures.

## First launch and application settings

Open Start Signal Studio.bat on Windows or Start Signal Studio.command on macOS; Python and dependencies are prepared automatically when necessary. See INSTALL.md for the full procedure. Open the gear icon (Application settings) to choose Romanian or English. Language changes immediately and is remembered independently of analysis sessions. Source filenames, numerical values, CSV headers and session identifiers are preserved. The settings dialog also links to installation instructions and CHANGELOG.md.

## Import CSV and select units

Click Import, choose the CSV, then check its layout, voltage channel, time column, voltage column, optional Population column, source time unit and source voltage unit. Automatic detection is a suggestion: verify ambiguous headers. A time waveform contains chronological time/voltage samples. An eye grid contains folded time/voltage bins and their counts; it cannot recover chronological sample order. Negative time and voltage values are supported. The full source is loaded; display zoom does not discard source points.

## Plots, panels and sessions

Choose 1 plot, 2 columns, 2 rows, 3 columns, 3 rows or 1 + 2. Click a plot to activate its settings. Drag splitters to resize; drag a panel handle onto another panel to swap positions. Each plot has independent channels, limits, markers and measurements. Close a plot using X and reopen it from Panels. Plots only / F11 hides settings and tables; F11 or Esc restores them. Save writes a JSON session; Open restores it. Source files must remain accessible at their saved paths.

## CH channels, opacity and overlays

Channels use distinct CH numbers and colours. Select Measured, Simulated or Reference / clock to identify their roles. Check channels and use the overlapping-squares button to overlay them in a panel. Opacity ranges from transparent to opaque; line style and colour are per channel. Clear CH comparison uses transparent single-colour densities. Density / persistence palette displays relative occupancy in several colours. Both modes can reveal spread; a uniform channel colour does not prove zero jitter. Display smoothing does not change raw measurements or source population.

Tools → Measured vs. simulated defaults to Keep application settings. Prepare each signal in a main graph, then choose A and B from the labelled graph/channel entries. The comparison reuses UI, clock/PLL, persistence, visible interval, time/voltage references, density rendering, colours, fonts and annotations. You may also configure channels one after another in a single graph; each channel remembers its configuration. Separate preserves the individual ranges. Common scales from graph A explicitly uses A's limits, while Overlay normally fits both configured windows. Align window starts translates B only in the comparison; it does not stretch its duration or normalize its voltage. Reimport settings refreshes snapshots after changing the main plots. Unchecking Keep application settings enables the earlier raw-source comparison and its explicit ideal-reference waveform UI. Imported histograms are not refolded by changing that UI. Eye comparison has no point-by-point waveform RMSE. The dialog exports the current PNG/PDF/SVG view. Axis labels remain authoritative after reference shifts and centering.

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

For startup problems, run the appropriate Start launcher with --check or --repair. Never copy a virtual environment between operating systems. See INSTALL.md for step-by-step setup and CHANGELOG.md for version history.

### Independent channel stroke width

Select a channel in the channel list, then adjust **Selected channel → Signal width**. Repeat for the other channel to choose a different width. Waveform lines and eye density layers have independent widths, retained in exports and saved sessions. Eye width changes here are cosmetic stroke weight, not the numerical EyeWidth metric. Exact cells deliberately keeps the original cell grid.

### Estimated BER, bathtub and 3D surface

Select a channel in Eye diagram mode, then **View → BER analysis / Bathtub / 3D**. Choose sampling time, statistical window, level separator, RX threshold, bit-1 probability and target BER. Gaussian NRZ estimates are available as a bathtub, time/threshold contour map, rotatable 3D surface or threshold sweep. Export PNG or JSON; settings persist per channel in sessions. This is not counted BER or RJ/DJ extrapolation; Population is not a bit count. See [BER analysis guide](BER_ANALYSIS.md).

The fifth BER plot option, **BER + RJ / DJ (Dual-Dirac)**, overlays total timing-model BER and an RJ-only reference, plus a jitter PDF with orange DJ and blue RJ budget bands at target BER. Bands are not exclusive physical regions. Enter manual RJ RMS/DJ delta-delta or optionally estimate from original waveform crossings in the background; Population alone is insufficient. See the RJ/DJ section of the [BER guide](BER_ANALYSIS.md).

For scope eye exports, the default bathtub now uses native threshold-band occupancy (explicitly a proxy, not counted BER). Both edges share the same time axis. RJ/DJ can overlay observed crossing CDF data, or labeled threshold occupancy when chronology is unavailable; see the scope-data section of the BER guide.


## Eye clarity (1.7.2)

Select an RX/TX channel, then enable **Eye clarity / visual noise reduction** under Selected channel. Start at 50–60% and 2x image refinement. Each channel keeps its own settings, including in saved sessions and image exports. Uncheck to compare the original; Exact cells bypasses processing.

Local density smoothing and weak-population attenuation are display operations. They can hide real rare jitter/noise events. Measurements, BER, masks and CSV data always use original populations. Interpolation improves image smoothness, not acquisition resolution; each cached image is capped at 2.1 million pixels.

Fit all adds vertical space unless manual limits are active. A boundary warning means the source contains population on its first or last voltage row. Missing data requires a wider vertical export from the instrument, not reconstruction.


## Clean contour (1.7.3)

Select a channel, then click **Apply preset: clean eye** under Selected channel. The preset uses Clean contour, 85% smoothing, 25% background threshold, 2x refinement and 0.60 stroke width. It preserves axis limits, colour, voltage amplitude and measurements. If Exact cells was active, the preset switches to Smooth so the filter is visible.

The new mode smooths horizontal population stripes along the voltage dimension, removes a local background floor before logarithmic colouring, and blends edges with soft transparency. Increase Background threshold toward 30–35% for a cleaner background; decrease toward 10–15% to retain weaker details. The percentage refers to local density, not voltage or a proportion of samples removed. Each channel is independent.

Filtered density retains the previous algorithm. Uncheck Eye clarity to inspect the original distribution. Clean contour can hide real rare jitter/noise populations; BER, mask tests, measurements and CSV data still use the original acquisition. It does not generate ideal-eye curves or recover clipped source data.


## Publication quality (1.7.4)

Select an eye channel and enable **Publication quality (anti-pixelation)** under Selected channel. It is independent of noise filtering and can be combined with Clean contour or used on the original density. Each channel keeps its own setting, also in saved sessions.

Visible density is interpolated cubically at screen/export size before stroke, colour and alpha mapping. Zoom and high-resolution export therefore sample the density rather than magnifying a small coloured bitmap. The 1x/2x/3x refinement control is bypassed and disabled while publication quality is enabled; its value is retained. Exact cells bypasses publication rendering.

For articles, select a white background and sufficient pixel dimensions in Export, with 300–600 DPI PNG, or PDF/SVG to retain vector text and axes. The supplied example is 4800×2880 at 600 DPI. Eye density remains rasterized, capped at 8.4 million pixels per layer even for larger exports. Temporary visible-region buffers keep memory bounded; rendering/export can take longer.

Interpolation adds no measured information. Coordinates, measurements, BER and mask validation retain original data. Describe visual interpolation/filtering in the article; Clean contour can hide real rare events.


## Adaptive background for noisy RX (1.7.5)

Select RX and click **Apply preset: noisy RX**. This enables Adaptive background, 85% visual smoothing, background threshold 40, stroke 1.00 and Publication quality on the selected channel only. Other channels, axes, voltage amplitude and measurements are preserved.

The display pipeline smooths population stripes, estimates an Otsu split of active density levels per time column, smooths these thresholds and subtracts a controlled fraction before a milder perceptual contrast mapping. This is heuristic display separation, not identification of physical noise. The [Otsu reference example](https://scikit-image.org/docs/stable/auto_examples/segmentation/plot_thresholding.html) describes the class-variance criterion; its use here on eye-density columns is specific to this application. No new dependency is required.

Threshold 40 subtracts 60% of the estimated split. Try 45–50 for less background, 30–35 to retain weaker events. This value is not voltage, physical noise removed or percentage of samples deleted. In Filtered density the control is disabled because that algorithm does not use it.

The legend marks Adaptive background (visual). Disable Eye clarity to compare the original density or select Exact cells. Filtering can hide real rare events, jitter or parts of broad rails. EyeHeight, EyeWidth, BER and masks retain original data; a negative original EyeHeight is not repaired by a visually open filtered eye. Disclose filtering/interpolation in articles.


## Selective traces (1.7.6)

**Apply preset: noisy RX** now selects Selective traces, 85% strength, threshold percentile 40, stroke 1.25 and Publication quality. It replaces the diffuse adaptive-background preset while preserving other channels and axes.

A trimmed mean along five-column segments in multiple directions measures local support. A native bin is either retained at its exact original population or hidden in the display copy. No new occupied bins, curves or bridges across native gaps are generated. Only column thresholds are smoothed; population values are not blurred. Publication interpolation occurs later for display.

Background threshold is a percentile of directional support, not voltage, physical noise or the proportion of samples removed. Try 50–60 for stronger selection or 20–30 for rare weak events. Visual exposure spans the 5th population percentile to min(selected contrast, 95th percentile). Colours are relative visual intensity, not BER.

This is not certain signal/noise classification and can hide real rare jitter. Measurements, BER, masks and CSV data remain original. Disable Eye clarity or use Exact cells to compare. See [Noise-filtering investigation](NOISE_FILTERING.md) for source findings and limitations.


## Start an eye view at zero (1.7.7)

In View, click **Shift eye start to 0**. The entire current window moves: −2…2 ns becomes 0…4 ns, without cropping the negative half. The same translation applies to all overlaid channels, markers, regions and mask drawings. It retains window width, tick step and Y scale, and works in ns/ps, Exact cells and Publication quality.

This per-plot reference is added to any existing eye-centre reference. Source synchronization offsets and measurements are unchanged. It persists in sessions and image exports, including PNG/JPG/PDF/SVG. **Undo X reference shift** removes only the extra translation and moves manual limits back. Fit all can subsequently expand the window to the entire source domain. Original CSV files are unchanged.


## Central view settings and reset (1.8.0)

Use **View settings** or **Reset view settings** above the sidebar, on the plot toolbar, or in the plot context menu. Reset restores native unfiltered display, standard channel colours/opacity/width, reference origins, automatic axes and fonts for this graph. It retains data, synchronization offsets, UI/Vref/measurement centre/binning, annotations, masks, other graphs and export preferences. Reset zoom only fits axes.

The live dialog groups Window and reference, Channel and noise, and Rendering and fonts. Choose a channel for individual appearance; all changes remain synchronized with the sidebar. There is one scroll area per page and a permanent reset button.

Exact eye crops now save and restore presentation settings. Directional filtering no longer rescales its slopes with total column count. If the original is available and verified by SHA-256 plus bin equality, filtering uses its full neighbourhood before extracting the selected columns and retains its colour-exposure reference. Real RX tests verify identical selected populations and RGBA mapping, including crop edges. Missing/unverified originals fall back to local processing. A bounded one-grid cache supplies context.

Cropping removes time intervals, not vertical noise. It does not make RX physically equivalent to TX. Density filters remain display selections and can hide real rare events; metrology uses native populations of the current file.


## Signal/background model (1.9.0)

Open View settings → Channel and noise, choose the channel and click **Separate signal / background (model)**. Choose Fade, Hide, Classification map or Original. Start at 25% model threshold, 8% background visibility and 4.5% band width. Raise the threshold for stronger selection; lower it or widen the bands if transitions disappear. Original compares the same density/exposure without the mask.

The model fits four constrained Gaussian bands plus a uniform background to phase-column population distributions. Its posterior is a model-dependent display estimate, not calibrated confidence, physical noise separation or BER. Green indicates estimated bands, red estimated background and grey indeterminate columns, which remain visible. Width is a manual constraint relative to occupied voltage range, not measured noise sigma. Coherent noise and rare genuine events can be misclassified.

The display mask only changes alpha or diagnostic colours. Native populations, EyeHeight/EyeWidth/jitter/masks/BER are unchanged. Fit results are reused when changing the threshold/action/opacity; changing width refits. Settings persist per channel in sessions/crops and image exports. Publication rendering samples the posterior and density in the same coordinates. Exact cells bypasses it; Reset view settings disables it. Disclose model-based selection when publishing and compare against original data.


## Smooth DDR / PCIe display
In View settings > Channel and noise, choose Smooth display (DDR / PCIe).
This selects Continuous density for the active plot and its overlays, disables
legacy filters on the selected channel and enables publication rendering.
Sparse time columns use linear inverse-CDF interpolation of voltage distributions
and renderer-sized antialiasing. Dense grids and available chronological trace
rasters use direct interpolation. This is a display hypothesis between marginal
distributions, not recovered chronological waveforms or improved acquisition
resolution. RX can remain physically broader than TX. Original samples, eye
measurements, jitter, BER, masks and axis references remain unchanged. Colour,
width and opacity remain adjustable. Export uses this rendering too; sessions
save the style. Exact cells provides the uninterpolated comparison.

### Density refinement (1.10.1)
View settings > Rendering and fonts > Density refinement / persistence ranges
from 0 to 3. In Continuous density, 0 retains more texture, 0.65 is the default
and 1–1.5 makes the display smoother. Larger values can soften real details.
Only rendering/export changes; measurements retain native data. Pixel-integrated
density replaces finite quantile splats. The value remains saved in sessions.
In luminous persistence mode it retains its existing smoothing function.


## Chronological eye rendering from a waveform
Import the original time/voltage waveform. Select Eye diagram, configure the
actual UI and, if used, external clock and UI per clock period under Timing.
Fine traces and Continuous density now rasterize chronological neighbours,
including phase wraps, instead of inferring trajectories from histogram columns.
Analysis retains the original folded samples. Changing rendering alone does not
change measurements. Unresolved phase jumps and detected source gaps are skipped.
Existing eye histograms are not automatically associated with nearby waveforms;
they may accumulate more acquisitions than any single waveform file. Confirm
UI and clock configuration. A histogram cannot recover chronological ordering.


## Eye intensity and background fading
View settings > Channel and noise > Highlight eye transitions applies Continuous
density and a per-channel tone preset: 2% relative floor, gamma 0.7, exposure 100%.
It disables legacy filters on the selected channel; UI, clock and axes remain.
Uncheck Eye intensity / background fading to compare the original rendering.
Relative density floor (0–30%) hides densities below a fraction of the full-grid
saturation percentile with a smooth alpha transition above it. This is not a
percentage of noise removed. Gamma (0.3–3) replaces logarithmic illumination;
smaller values brighten intermediate densities. Exposure (10–300%) adjusts colour
brightness separately from channel opacity. Begin with a 1–2% floor.
Rare densities can be noise, real jitter or rare real transitions. This is visual
suppression, not physical signal/noise separation. EyeHeight, EyeWidth, jitter,
BER and mask measurements retain every original sample, including hidden events.
A visually larger opening is not a physically improved signal. Settings work on
chronological traces and histograms, heatmaps and channel overlays, and export.
They persist per channel in sessions and crop metadata. Reset display disables
them; Exact cells bypasses them. Calibration does not change when zooming.


### Preserve weak transitions (1.11.1 correction)
Enabled by default under View settings > Channel and noise, including when
loading older sessions. The density floor now controls continuous fading instead
of deleting every density below a global threshold. Rare/fast transitions can
have low occupancy too. Exposure and gamma change colours independently of alpha;
zero population remains transparent. Moderate colour compression keeps low and
intermediate densities visible. Unchecking the option restores strict rejection,
which can hide genuine rare transitions. This is not certain noise identification:
real noise can also remain visible. No data, measurements or UI/clock settings
change. The option is saved per channel in sessions and crop appearance metadata.


## Scope Spectrum: separate occupancy by colour (1.12)
Highlight eye transitions now enables the selected channel's density palette
and selects Scope Spectrum for the active plot. Alternatively select it under
Rendering and fonts > Eye palette, with tone mapping and Preserve weak
transitions enabled. Violet/blue represents rare densities, cyan/green medium,
and yellow/red high densities. This is not a calibrated instrument palette or
certain signal/noise classification: real rare transitions may also be violet.
Native low-density support is no longer faded a second time through alpha.
Transparency only antialiases support boundaries; zero population stays empty.
The floor adjusts colour contrast in this mode rather than rejecting rare data.
Exposure and gamma also adjust colour. Full-grid minimum/reference densities
keep the calibration stable at zoom and export. Monochrome channel overlays
retain gentler alpha weighting so one layer does not cover another entirely.
Palette is per plot; other tone controls remain per channel. Original samples,
measurements, UI and clock configuration are unchanged. Sessions and export
retain the palette and presentation.


## Board external clock: confirmed edges (1.13)
Select C2 under Timing > Clock / reference. External clock hysteresis (%) ranges
from 0 to 30, with 10% for new configurations. The detector arms below the lower
threshold and confirms above the upper threshold, each displaced by the chosen
fraction of the 5/95% clock amplitude around the central threshold. It retains
the last interpolated central crossing in that confirmed excursion. It does not
smooth timestamps, implement a PLL or derive a clock from data. Full-amplitude
glitches crossing both thresholds are not generically removed.
Zero exactly reproduces the previous threshold-only detector. The setting is
shared by folding, chronological trace rendering, reference alignment and phase
jitter relative to the clock. It can change measured values: this is timing
configuration, not a cosmetic filter. Original samples/files remain intact.
Sessions save the value; older sessions without it load zero for reproducibility.
Reset display preserves it. Actual UI/rate and UI per clock period must still
match the measurement. On the supplied C2 captures, 10% qualification changes RX
504 to 500 edges and TX 1003 to 1000. This alone does not resolve the entire visual
difference from the scope or establish the correct PCIe generation.


## PCIe Gen3 / external 100 MHz clock preset
Import chronological C1 data and C2 clock from the same acquisition. Select C1
and choose C2 under Timing > Clock / reference, then apply PCIe Gen3 / external
100 MHz clock. It configures 125 ps UI, 80 UI per nominal clock period, automatic
clock threshold and 10% hysteresis. A valid external reference must already be
selected. The preset does not select channels, recover timing from data, apply
offsets, equalize amplitudes, remove samples or enable compliance masks.
Prepared RX/TX sessions are under teste/rezultate/pcie_gen3. Open their JSON files
through Signal Studio > Open. They reference the original Desktop/pcie TXT files;
these must remain accessible. SHA-256 and source sample counts were verified.
Correct rate configuration does not guarantee an open eye or equivalence to a
scope configured with different reference processing or measurement conditions.


## External clock Type-II PLL (1.14)
Timing > External clock recovery selects raw external edges or a custom Type-II
second-order linearized PLL. It uses C2 only; it never substitutes the experimental
local C1 phase tracker. H(s)=(2*zeta*wn*s+wn²)/(s²+2*zeta*wn*s+wn²), wn=2*pi*fn.
External phase residuals pass through a causal bilinear realization on the clock
edge-index grid. Initial carrier frequency uses the median external period.
Natural frequency fn is not the -3 dB bandwidth. The derived bandwidth is
fn*sqrt(1+2*zeta²+sqrt((1+2*zeta²)²+1)), about 2.06*fn at zeta=0.707.
Default fn=1.5 MHz and zeta=0.707 are software CUSTOM values, not a normative PCIe
PLL or confirmed scope settings. Critical damping of the poles is zeta=1.
Copy instrument settings and verify the model type; vendor PCIe PLLs can have
transfer functions different from this custom model.
The Gen3 external preset enables PLL, keeps current custom parameters, and sets
125 ps nominal UI and multiplier 80. Estimated bit rate is recovered external
clock frequency times that multiplier, displayed separately from nominal rate
and measured raw clock. A 100 MHz reference alone cannot identify PCIe generation.
Changes apply to folding, rendering and phase jitter measurements, not only image
appearance. Samples and files remain original. The report counts samples inside
and outside available clock coverage. Estimated settling time is 8/(zeta*2*pi*fn);
settling samples are retained. This is not an instrument-validated or compliance
PLL. Invalid edge sequences and excessive bandwidths are rejected explicitly.
Sessions persist configuration and derived metadata. Older sessions retain raw
edges. Reset display does not reset timing parameters.
Official model reference: https://cdn.teledynelecroy.com/files/manuals/wavepulser-40ix-manual.pdf


## Inspect falling or rising eye transitions (1.15)
View settings > Channel and noise > Eye transitions (waveform) selects All
transitions, Falling only (1→0), or Rising only (0→1). The display uses actual
chronological sample pairs at their original phase relative to C2/PLL. It never
aligns transitions to create an ideal mean trajectory. Tables and numerical eye
metrics still use the full signal; timing settings and original samples remain.
Selection uses nearest crossings at the midpoint of 5/95% voltage levels, within
0.45 UI, the actual pair slope, and intersection with the 10–90% transition body.
Opposite-slope ringing remains in the full view. This is neither bit decoding nor
certain signal/noise identification. Exposure is relative to the selected view;
the same colour need not mean the same absolute count between full and selected
views. Axes remain shared, and legends explicitly mark visual selection.
Export preserves the current view; sessions save it per channel. Exact cells
and the time waveform bypass it. Histograms without chronology cannot provide
this selection. Reset display returns to All transitions.
A verified RX example is under teste/rezultate/tranzitii_rx. The prepared JSON
session uses the original C1/C2 TXT files; source data and full measurements were
verified unchanged by switching the display selection.


## Complete-eye display with finite temporal persistence (1.16)
View settings > Channel and noise > Complete eye — 256 ns persistence returns to
all transition directions and draws a fixed central 256 ns interval. Clock, PLL,
nominal UI and original phase remain unchanged. It does not search for the most
open eye or identify noise across the full acquisition.
Display persistence (ns; 0 = full capture) sets only the drawn duration. Zero or
a duration longer than the capture displays everything. Window position (%) is
0 at the beginning, 100 at the end and 50 in the middle of valid clock coverage.
The plot explicitly states visible duration and that measurements use the full
capture. Events outside the window remain in source files and numerical analysis
but are not drawn in this view. Colours are relative to the selected interval.
A more open short-window eye does not describe full-capture jitter or opening.
Show full capture resets persistence to zero; Reset display also restores all
transition directions. Settings persist per channel; exports retain the scope
notice. Exact cells and time-domain display bypass finite persistence. Original
samples are never deleted, resampled or re-aligned by this display selection.
Prepared RX example: teste/rezultate/ochi_complet/RX_ochi_complet_256ns.json.


## Unified display controls and image 3 preset (1.17)
All live display controls now belong to View settings. The sidebar and expanded
View settings window share the same actual controls, rather than separate copies.
Choose the channel at the top, then use Channel and noise, Axes and overlay, or
Rendering and fonts. Search selects the matching page. There is one vertical
scroll area. Closing the expanded window returns the controls to the sidebar.

To reproduce the third panel of RX_persistenta_comparatie.png, select RX and use
Channel and noise > Like image 3 — 64 ns. This sets 64 ns display persistence at
50% position, all transitions, continuous chronological rendering, publication
quality, Spectrum osciloscop, preserved weak transitions, 2% floor, gamma 0.7 and
100% exposure. It preserves the current clock, PLL, UI and axes. For the supplied
RX example open RX_ochi_complet_64ns.json: it also contains the C1/C2 source paths
and the external-clock configuration used for that comparison.

The displayed subset is a fixed central interval, not the full capture with
noise removed. Measurements still use all source data. The interval notice
remains on exported figures. Show full capture or persistence 0 restores all data
to the display. If the source is only an unordered eye histogram, a chronological
64 ns window cannot be selected; load the original time/voltage waveform.


## Universal CSV display preset (1.17.1)
After importing any supported CSV, choose View settings > Channel and noise >
Preset: clear transitions (image 3). This replaces the older Like image 3 — 64 ns
button and works directly on both chronological waveforms and eye histograms.
No additional files or prepared session are required.

Both use continuous density, scope spectrum colours, publication quality,
preserved weak transitions, 2% visual density floor, gamma 0.7, exposure 100%,
refinement 0.65, saturation percentile 99.5%, opacity 100% and width 1.25. Old
clarity filters and directional selections are cleared. On waveforms the preset
also selects the fixed central 64 ns interval. On an eye histogram it styles the
full diagram: it does not invent a chronological 64 ns subset. The adjacent note
explains the active scope. Original measurements, clock, PLL, UI and source data
are unchanged. The resulting shape and detail remain limited by the input data.


## Eye clarity: visibility by density colour (1.18)
View settings now has a dedicated Eye clarity tab. Highlight transitions replaces
the older image 3 preset name and still supports both waveforms and eye CSVs.
Choose a channel, apply it, then adjust five visibility sliders: very low, low,
medium, high and peak density. 0% hides a band visually; 100% keeps its base
visibility. The gradient and swatches follow the active palette. The scope
palette goes from violet/blue through cyan and green to yellow/red.

The bands follow displayed intensity after contrast and exposure, rather than
voltage or sample identity. Changing contrast or exposure can move a density
into another band. In single-colour CH overlays the same density bands control
opacity. Band transitions are gradual. Only alpha is changed; raw data,
measurements, UI, clock and PLL are untouched. Low density can include genuine
rare transitions and jitter tails, so colour alone is not a noise classifier.

All density bands to 100% cancels fading without changing contrast. Highlight
transitions and Reset display also restore all bands to 100%. Values are
independent per channel, saved in sessions, recorded in reports and used in
exports. Old sessions default to neutral 100% bands. Exact cells bypasses them.
The same tab holds collapsible contrast/exposure and temporal persistence
controls, without nested vertical scroll areas.

To hide the density visibility annotation, uncheck View settings > Eye clarity > Show density fading note (1.18.1). This also hides it in exports; the choice is saved per plot in the session. Fading and measurements are unchanged.
