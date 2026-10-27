"""Optional --real checks the user's read-only LeCroy/Ansys source pair."""
from pathlib import Path
import sys
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.signal_studio import Studio, safe_json
from signalstudio.analysis_core import SignalData, load_signal


def generated(name,shift=0):
    x=np.linspace(-1.25e-9,3.75e-9,240);y=np.linspace(.2,1.6,180)
    xx,yy=np.meshgrid(x,y);curve=.9+.55*np.sin(xx/2.5e-9*2*np.pi)
    h=30*np.exp(-((yy-curve-shift)/.025)**2)+20*np.exp(-((yy-(1.8-curve)-shift)/.025)**2)
    h[h<.001]=0
    return SignalData(name,'','eye',xx.ravel(),yy.ravel(),h.ravel())


def check():
    app=Q.QApplication.instance() or Q.QApplication([]);w=Studio();errors=[]
    root=Path(__file__).resolve().parents[2];out=root/'teste/rezultate/suprapunere_eye';out.mkdir(parents=True,exist_ok=True)
    w.error=lambda exc:errors.append(str(exc))
    try:
        if '--real' in sys.argv:
            base=Path('/Users/andrei/Desktop/Lecroy & Ansys DDR3')
            simulated=load_signal(base/'Ansys/Dupa popularizare/Write/WRITE_eye_population.csv')
            measured=load_signal(base/'Lecroy/Write-DDRAL1Eye--Trace--00000.CSV')
            assert simulated.eye_display is not None
        else:simulated=generated('Simulat');measured=generated('Masurat',.04)
        simulated.role='Simulat';measured.role='Masurat'
        w.add_signal(simulated);w.add_signal(measured);w.ui.setValue(2500)
        w.prepare_eye_comparison();w.render_timer.stop();w.render();assert 'status' not in w.metrics,w.metrics
        simulated.fine_eye=False
        w.channel_fine_eye.setChecked(False);w.render_timer.stop();w.render();assert 'status' not in w.metrics,w.metrics
        before=w.metrics.copy();raw=measured.w.copy();raw_v=measured.v.copy();raw_t=measured.t.copy()
        w.channel_fine_eye.setChecked(True);w.render_timer.stop();w.render();assert 'status' not in w.metrics,w.metrics
        assert measured.fine_eye and not simulated.fine_eye
        assert len(w.figure.axes)==1 and len(w.ax.images)==2
        assert len(w.ax.collections)==0  # no inferred peak tracks
        for key in ('population','peak_to_peak_v','eye_width_observed_s','eye_height_observed_v','eye_hist_jitter_pp_s'):
            assert w.metrics.get(key)==before.get(key),(key,w.metrics.get(key),before.get(key))
        np.testing.assert_array_equal(measured.w,raw)
        assert all(image.get_array().shape[-1]==4 for image in w.ax.images)
        # Clear channel identification and no contours based on coarse population.
        legend=[text.get_text() for text in w.ax.get_legend().get_texts()]
        assert len(legend)==2 and 'CH' in legend[0] and '70%' in legend[0]
        assert 'densitate continua' in legend[0]
        # Each image is translated to its own zero; voltage extent is not scaled.
        assert w.eye_zero_time.isChecked() and w.eye_zero_voltage.isChecked()
        for signal,image in ((measured,w.ax.images[0]),(simulated,w.ax.images[1])):
            dx,dy=w.eye_display_shift(signal);grid=w.visual_eye_grid(signal,None,None,None)
            np.testing.assert_allclose(np.diff(image.get_extent()[2:]),np.diff(grid['ye'][[0,-1]]))
            if signal.initial_view.get('eye_center_ps') is not None:
                assert abs(signal.initial_view['eye_center_ps']*1e-12+signal.offset+dx)<1e-20
        np.testing.assert_array_equal(measured.v,raw_v);np.testing.assert_array_equal(measured.t,raw_t)
        # Raw marker coordinates round-trip through a referenced display.
        from types import SimpleNamespace
        w.marker_mode.setChecked(True);w.markers=[]
        w.press(SimpleNamespace(inaxes=w.ax,button=1,xdata=0.,ydata=0.,x=-999,y=-999))
        dx,dy=w.eye_display_shift(measured)
        assert abs(w.markers[0]['t']+dx)<1e-20 and abs(w.markers[0]['v']+dy)<1e-12
        w.marker_mode.setChecked(False);w.markers=[];w.render_timer.stop();w.render();assert 'status' not in w.metrics,w.metrics
        w.figure.set_size_inches(14,8)
        w.figure.savefig(out/('comparatie_reala.png' if '--real' in sys.argv else 'comparatie_demo.png'),dpi=130,facecolor=w.figure.get_facecolor())
        # Rainbow persistence keeps the same populations, jitter and eye dimensions.
        w.mask_enabled.setChecked(True);w.render_timer.stop();w.render();assert 'status' not in w.metrics,w.metrics;original_metrics=w.metrics.copy()
        w.channel_eye_heatmap.setChecked(True);w.render_timer.stop();w.render();assert 'status' not in w.metrics,w.metrics
        for key in ('population','peak_to_peak_v','eye_hist_jitter_pp_s','mask_population_hits','mask_status'):
            assert w.metrics.get(key)==original_metrics.get(key),(key,w.metrics.get(key),original_metrics.get(key))
        assert measured.eye_heatmap and len(w.figure.axes)==2
        w.mask_enabled.setChecked(False);w.render_timer.stop();w.render();assert 'status' not in w.metrics,w.metrics
        w.canvas.draw()
        w.figure.savefig(out/('persistenta_reala.png' if '--real' in sys.argv else 'persistenta_demo.png'),dpi=130,facecolor=w.figure.get_facecolor())
        payload=safe_json(w.session_payload());assert payload['sources'][1]['fine_eye'] and payload['sources'][1]['eye_heatmap']
        assert payload['view']['eye_zero_time'] and payload['view']['eye_zero_voltage']
        w.list.setCurrentRow(0);assert not w.channel_fine_eye.isChecked() and not w.channel_eye_heatmap.isChecked()
        w.list.setCurrentRow(1);assert w.channel_fine_eye.isChecked() and w.channel_eye_heatmap.isChecked()
        snapshot=w.metrics.copy()
        w.set_eye_palette_for_visible(True);w.render_timer.stop();w.render();assert 'status' not in w.metrics,w.metrics
        assert measured.eye_heatmap and simulated.eye_heatmap
        assert w.metrics.get('peak_to_peak_v')==snapshot.get('peak_to_peak_v')
        w.figure.savefig(out/('ambele_persistenta_reala.png' if '--real' in sys.argv else 'ambele_persistenta_demo.png'),dpi=130,facecolor=w.figure.get_facecolor())
        w.set_eye_palette_for_visible(False);w.render_timer.stop();w.render();assert 'status' not in w.metrics,w.metrics
        assert not measured.eye_heatmap and not simulated.eye_heatmap
        assert not errors,errors
        print('EYE COMPARISON OK: symmetric transparent layers, continuous full density, independent checkbox, raw metrics unchanged, zero references, palette, markers and session flags.')
    finally:w.close();app.processEvents()


if __name__=='__main__':check()
