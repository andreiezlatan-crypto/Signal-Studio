"""Universal image-3 preset applies directly to original eye CSVs and waveforms."""
from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
from unittest.mock import patch
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.signal_studio import Studio, safe_json
from signalstudio.eye_appearance import snapshot
from teste.interfata.check_workspace import wait_for


def redraw(s):
    s.render_timer.stop(); s.render(); assert 'status' not in s.metrics, s.metrics; s.canvas.draw()


def main():
    app = Q.QApplication.instance() or Q.QApplication([]); s = Studio(); restored = Studio()
    eye = Path.home()/'Desktop/Lecroy & Ansys DDR3 & PCIe/Lecroy/PCIe/rx/RX DATA/RXEye--Trace--00000.XMLper--00000.CSV'
    out = Path('teste/rezultate/ochi_complet'); out.mkdir(parents=True, exist_ok=True)
    try:
        s.load_path(eye); wait_for(app, lambda: not s.loading and len(s.signals) == 1, timeout=60)
        data = s.selected(); assert data.kind == 'eye'; redraw(s)
        metrics = deepcopy(s.metrics); original = (data.t.copy(), data.v.copy(), data.w.copy())
        ui = s.ui.value(); clock = s.reference(); pll = s.clock_pll_config()
        assert s.clear_eye_64.isEnabled()
        with patch.object(Q.QFileDialog, 'getOpenFileName', side_effect=AssertionError('Preset must not ask for another file')):
            s.clear_eye_64.click(); redraw(s)
        assert len(s.signals) == 1 and s.selected() is data
        assert data.eye_persistence_ns == 0 and data.eye_transition_view == 'Toate tranzitiile'
        assert data.eye_tone_enabled and data.eye_heatmap and data.eye_publication_quality and not data.eye_cleanup
        assert s.render_style.currentText() == 'Densitate continua' and s.cmap.currentText() == 'Spectrum osciloscop'
        assert safe_json(metrics) == safe_json(s.metrics)
        for a, b in zip(original, (data.t, data.v, data.w)): np.testing.assert_array_equal(a, b)
        assert (s.ui.value(), s.reference(), s.clock_pll_config()) == (ui, clock, pll)
        assert 'intreaga diagrama' in s.preset_scope_note.text()
        assert not any(x.get_gid() == 'display_persistence_scope' for x in s.ax.texts)
        s.write_json(out/'RX_CSV_preset_tranzitii_clare.json', s.session_payload())
        s.figure.savefig(out/'RX_CSV_preset_tranzitii_clare.png', dpi=160)
        restored.load_session_payload(s.session_payload())
        wait_for(app, lambda: not restored.loading and len(restored.signals) == 1, timeout=60); redraw(restored)
        assert snapshot(restored.selected()) == snapshot(data)
        with TemporaryDirectory() as folder:
            path = Path(folder)/'any_waveform.csv'
            t = np.arange(0, 1e-6, .05e-9); v = np.tanh(4*np.sin(np.pi*t/2e-9))
            np.savetxt(path, np.column_stack((t, v)), delimiter=',', header='Time_s,Voltage_V', comments='')
            s.load_path(path); wait_for(app, lambda: not s.loading and len(s.signals) == 2)
            assert s.selected().kind == 'waveform'; s.ui.setValue(2000); s.mode.setCurrentText('Eye diagram'); s.apply_eye_tone_preset(); redraw(s)
            metrics = deepcopy(s.metrics); hist_style = snapshot(data)
            s.channel_cleanup.setChecked(True); s.smoothing.setValue(3); s.opacity_value.setValue(15)
            s.clear_eye_64.click(); redraw(s)
            assert s.selected().eye_persistence_ns == 64 and s.selected().eye_persistence_position == 50
            assert s.selected().eye_transition_view == 'Toate tranzitiile'
            assert s.smoothing.value() == .65 and s.selected().opacity == 1
            assert safe_json(metrics) == safe_json(s.metrics) and snapshot(data) == hist_style
            assert any(x.get_gid() == 'display_persistence_scope' for x in s.ax.texts)
        print('Universal preset OK: original RX CSV direct async import, enabled button/no other file, full histogram styling, unchanged source/metrics/UI/clock, session restore; arbitrary waveform 64 ns and independent channel style.')
    finally: s.close(); restored.close()


if __name__ == '__main__': main()
