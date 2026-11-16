"""Two-dimensional eye comparison without fitting or voltage normalization."""
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.colors import to_rgb
from .analysis_core import fold_points, eye_histogram
from .eye_comparison import native_grid
from .appearance import palette
from .localization import tr


def is_eye_comparison(a, b, studio=None):
    return (a.kind == 'eye' or b.kind == 'eye' or
            studio is not None and studio.mode.currentText() == 'Eye diagram' and
            a.kind == b.kind == 'waveform')


def eye_layer(source, ui_s):
    if source.kind == 'eye':
        grid = native_grid(source)
        offset = source.offset
    elif source.kind == 'waveform':
        t, v, w = fold_points(source, ui_s)
        h, x, y = eye_histogram(t, v, w, discrete=False)
        grid = dict(hist=h, xe=x, ye=y)
        offset = 0.
    else:
        raise ValueError('Compară eye cu eye sau cu un waveform; S-parameters au alt domeniu.')
    hist = np.asarray(grid['hist'])
    occupied = np.any(hist > 0, axis=1)
    if not occupied.any():
        raise ValueError('Canal fără populație eye pozitivă.')
    levels = (grid['ye'][:-1] + grid['ye'][1:]) / 2
    # Physical amplitudes come from occupied source samples, not bin edges.
    good = np.isfinite(source.v) & (np.asarray(source.w) > 0)
    low, high = float(np.min(source.v[good])), float(np.max(source.v[good]))
    return dict(hist=hist, extent=((grid['xe'][0] + offset) / 1e-9,
                                 (grid['xe'][-1] + offset) / 1e-9,
                                 grid['ye'][0], grid['ye'][-1]),
                voltage_bounds=(float(levels[occupied].min()), float(levels[occupied].max())),
                minimum=low, maximum=high, peak_to_peak=high-low)


def eye_comparison_figure(a, b, mode, figure, ui_s):
    if mode == 'Diferență':
        raise ValueError('Eye este o distribuție 2D: alege Suprapus sau Separat. RMSE de waveform nu se aplică.')
    layers = [eye_layer(source, ui_s) for source in (a, b)]
    colors = palette(plot=True)
    figure.clear(); figure.set_layout_engine('constrained')
    figure.set_facecolor(colors['plot'])
    axes = list(figure.subplots(2, 1, sharex=True, sharey=True)) if mode == 'Separat' else [figure.add_subplot(111)]
    source_colors = ['#22a5bf', '#e68a35']
    handles = []
    for i, (source, layer) in enumerate(zip((a, b), layers)):
        ax = axes[i] if mode == 'Separat' else axes[0]
        h = layer['hist']; positive = h > 0
        intensity = np.zeros(h.shape, dtype=float)
        intensity[positive] = np.log1p(99 * h[positive] / float(h.max())) / np.log(100.)
        rgba = np.empty((*h.shape, 4), dtype=np.float32)
        rgba[..., :3] = to_rgb(source_colors[i])
        rgba[..., 3] = intensity * (.72 if mode != 'Separat' else 1.)
        ax.imshow(rgba, origin='lower', aspect='auto', interpolation='nearest', extent=layer['extent'])
        handle = Line2D([], [], color=source_colors[i], lw=2, label=source.name)
        handles.append(handle)
        if mode == 'Separat':
            ax.legend(handles=[handle]); ax.set_title(source.name)
    if mode != 'Separat':
        axes[0].legend(handles=handles)
    xlim = (min(layer['extent'][0] for layer in layers), max(layer['extent'][1] for layer in layers))
    lo = min(layer['voltage_bounds'][0] for layer in layers)
    hi = max(layer['voltage_bounds'][1] for layer in layers)
    pad = max((hi-lo)*.04, 1e-12)
    for ax in axes:
        ax.set_facecolor(colors['plot']); ax.set_xlim(xlim); ax.set_ylim(lo-pad, hi+pad)
        ax.set_ylabel('Voltage (V)'); ax.grid(alpha=.16, color=colors['grid'])
        ax.tick_params(colors=colors['text'])
        for item in (ax.xaxis.label, ax.yaxis.label, ax.title): item.set_color(colors['text'])
        for spine in ax.spines.values(): spine.set_color(colors['border'])
        legend = ax.get_legend(); legend.get_frame().set_facecolor(colors['surface'])
        for item in legend.get_texts(): item.set_color(colors['text'])
    axes[-1].set_xlabel('Time (ns)')
    note = tr('Distribuții eye complete, aceleași scări X/Y; fără fit, deplasare automată sau normalizare de tensiune. '
              'Intensitatea este relativă fiecărui canal. Histogramele importate își păstrează coordonatele.')
    if any(source.kind == 'waveform' for source in (a, b)):
        note += ' '+tr('Waveform pliat cu UI = {ui:g} ps și referință ideală, fără clock extern/PLL.').format(ui=ui_s/1e-12)
    return figure, dict(kind='eye', layers=layers, bounds=xlim, unit='V', rmse=None,
                        maximum=None, note=note)
