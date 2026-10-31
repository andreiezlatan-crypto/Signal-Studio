"""Live per-channel density sliders, real RX invariants, export and restoration."""
from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
import json
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.signal_studio import Studio, safe_json
from signalstudio.analysis_core import load_signal
from signalstudio.eye_tone import BAND_FIELDS
from signalstudio.eye_appearance import snapshot
from signalstudio.view_controls import ViewControlsDialog
from signalstudio.export_settings import ExportSettings, export_figure
from teste.interfata.check_workspace import wait_for


def redraw(s):
    s.render_timer.stop(); s.render(); assert 'status' not in s.metrics, s.metrics; s.canvas.draw()


def main():
    app=Q.QApplication.instance() or Q.QApplication([]);s=Studio();loaded=Studio();dialog=None
    out=Path('teste/rezultate/vizibilitate_densitate');out.mkdir(parents=True,exist_ok=True)
    try:
        session=Path('teste/rezultate/ochi_complet/RX_ochi_complet_64ns.json')
        s.load_session_payload(json.loads(session.read_text()))
        wait_for(app,lambda:not s.loading and len(s.signals)==2,timeout=60)
        s.clear_eye_64.click();redraw(s)
        original=s.selected().v.copy();stats=deepcopy(s.metrics);other=snapshot(s.signals[1])
        clock=s.reference();pll=s.clock_pll_config();ui=s.ui.value();grid=s.selected().eye_trace_cache['direction_grid']
        s.figure.savefig(out/'RX_densitati_complete.png',dpi=160)
        s.eye_band_sliders['eye_band_rare'].setValue(5)
        s.eye_band_values['eye_band_low'].setValue(25)
        s.eye_band_sliders['eye_band_mid'].setValue(85);redraw(s)
        assert s.eye_band_values['eye_band_rare'].value()==5
        assert [getattr(s.selected(),key) for key in BAND_FIELDS]==[5,25,85,100,100]
        assert s.selected().eye_trace_cache['direction_grid'] is grid
        assert safe_json(stats)==safe_json(s.metrics) and snapshot(s.signals[1])==other
        np.testing.assert_array_equal(s.selected().v,original)
        assert s.reference() is clock and s.clock_pll_config()==pll and s.ui.value()==ui
        s.figure.savefig(out/'RX_densitati_estompate.png',dpi=160)
        assert s.display_panel.tabs.tabText(0)=='Claritate eye'
        dialog=ViewControlsDialog(s);dialog.show();app.processEvents()
        assert len(dialog.findChildren(Q.QScrollArea))==1
        assert all(s.display_panel.isAncestorOf(slider) for slider in s.eye_band_sliders.values())
        dialog.grab().save(str(out/'Claritate_eye_slidere.png'));dialog.close();dialog=None
        payload=s.session_payload();s.write_json(out/'RX_vizibilitate_densitati.json',payload)
        loaded.load_session_payload(payload);wait_for(app,lambda:not loaded.loading and len(loaded.signals)==2,timeout=60);redraw(loaded)
        assert snapshot(s.selected())==snapshot(loaded.selected())
        for key in BAND_FIELDS:s.eye_band_sliders[key].setValue(0)
        redraw(s);assert safe_json(stats)==safe_json(s.metrics)
        s.reset_eye_bands();redraw(s)
        assert all(getattr(s.selected(),key)==100 for key in BAND_FIELDS)
        s.eye_band_sliders['eye_band_low'].setValue(25)
        s.render_style.setCurrentText('Celule exacte');assert not s.eye_band_controls.isEnabled()
        s.render_style.setCurrentText('Densitate continua');assert s.eye_band_controls.isEnabled()
        redraw(s)
        with TemporaryDirectory() as temp:
            for fmt in ('png','pdf'):
                target=Path(temp)/('bands.'+fmt)
                export_figure(s.figure,target,ExportSettings(width=1200,height=800,dpi=160,format=fmt))
                assert target.stat().st_size>1000
        s.clear_eye_64.click();assert all(getattr(s.selected(),key)==100 for key in BAND_FIELDS)
        s.eye_band_sliders['eye_band_rare'].setValue(0);s.reset_display_settings()
        assert all(getattr(s.selected(),key)==100 for key in BAND_FIELDS)
        # Same controls work on an unordered eye CSV, without claiming 64 ns.
        loaded.load_path('examples/eye_grid.csv');wait_for(app,lambda:not loaded.loading and len(loaded.signals)==3)
        loaded.clear_eye_64.click();redraw(loaded);stats=deepcopy(loaded.metrics)
        assert loaded.selected().kind=='eye' and loaded.selected().eye_persistence_ns==0
        loaded.eye_band_sliders['eye_band_low'].setValue(0);redraw(loaded)
        assert safe_json(stats)==safe_json(loaded.metrics)
        print('Density UI OK: dedicated tab, gradient/sliders, real RX/source/metrics/clock/PLL/UI and cache unchanged, channel isolation, session, exact-cell bypass, reset, eye CSV and PNG/PDF.')
    finally:
        if dialog:dialog.close()
        s.close();loaded.close()


if __name__=='__main__':main()
