# RX/TX filtering investigation

The supplied RX and TX CSV files are accumulated eye-population grids. The companion XMLper headers report 5,866 sweeps for RX and 923 for TX. This is not a counted-bit total or proof that extra RX population is noise. The eye header identifies Source=Eye, without an authoritative mapping to C1/C2. The user uses the RX/TX CSVs; C1/C2 are not silently substituted.

Broad Gaussian smoothing, density subtraction, Hessian ridge weighting and isodensity contours were reviewed on the real files. Smoothing created diffuse bands; aggressive subtraction removed useful parts of rails. The final selectable display method retains native cells with directional support, without blurring their counts. It remains heuristic, not a reconstruction of a clean waveform. The actual comparison is in `teste/rezultate/claritate_eye/rx_trase_selective_comparatie.png`.

Filtering a histogram cannot uniquely recover chronological samples or classify every event as noise. Teledyne LeCroy describes a continuous-waveform workflow with clock recovery and optional equalization for constructing eyes: [eye-diagram framework](https://cdn.teledynelecroy.com/files/whitepapers/jitter_noise_duality.pdf). Its actual time-domain ERES noise filtering uses FIR low-pass filters with a bandwidth tradeoff: [Enhanced Resolution](https://www.teledynelecroy.com/doc/digital-oscilloscopes-enhanced-resolution). Those operations were not imitated by substituting an unverified source waveform.

Selective traces uses a five-column trimmed mean in multiple directions to obtain support, then retains native cells above a column-local percentile threshold. The trimmed extremes prevent a single bright outlier from supplying support alone. Original zero bins remain zero; no trajectory fitting or gap filling occurs. Constant/nonseparable fields are not turned into artificial eyes. A fixed visual exposure avoids the washed appearance. Interpolation for publication is separate.

The original signal remains authoritative for EyeHeight, EyeWidth, masks and BER. The selected view can hide real rare events and has to be disclosed as filtered/interpolated if published. It cannot establish that RX is physically equivalent to TX.


## Crop/display corrections in 1.8.0

The crop path previously discarded the source filter/publication settings and enabled different fine/heatmap defaults. In addition, directional slopes scaled with total grid width, so selecting fewer columns changed the detector. Both were corrected. A verified parent grid now provides filter neighbourhood beyond the crop boundaries and the original density exposure; actual RX native filtered cells and RGBA values match the corresponding full-source region. Metadata stores appearance only, not altered populations.

LeCroy documents relative population colour grading and Eye Saturation as display controls: [SDA Expert manual](https://cdn.teledynelecroy.com/files/manuals/sdax-im-eng.pdf). These controls affect appearance, not physical noise. Cropping selects the time domain and does not remove vertical noise or ISI. Reset view settings and a centralized live dialog now make the display state explicit and reversible.


## Conditional classification in 1.9.0

The new signal/background mode is an explicit weighted Gaussian-mixture plus uniform-background hypothesis, not a claim that physical signal and noise have been uniquely recovered. Four constrained bands are initialized from weighted voltage quantiles per phase column and updated using weighted EM. The model is fitted on bounded voltage groups; posterior values are evaluated on every native row. Uniform/nonseparable columns are left undetermined and visible.

The raw population histogram is unchanged. A separate posterior mask controls Fade/Hide/Classification map/Original. Publication rendering samples both arrays in identical coordinates. Threshold/opacity updates reuse the fit. A verified original context preserves the posterior on cropped windows. Report parameters and small diagnostics are serialized, not posterior arrays.

Gaussian-shaped noise distributions are described in [LeCroy Noise Measurements](https://www.teledynelecroy.com/doc/noise-measurements-using-your-lecroy-oscilloscope), but that does not validate a uniform-background mixture for every eye. Our classifier is an application-specific display hypothesis: structured noise, ISI, clipped sources and rare jitter can be misclassified. The manual band-width limit can hide genuine spread. Measured eye openings and BER remain based on native data.
