"""Real PCIe rendering: independent filters, metrology, scales and sessions."""
from pathlib import Path
from copy import deepcopy
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.signal_studio import Studio, safe_json
from signalstudio.analysis_core import load_signal
from signalstudio.eye_comparison import native_grid
from signalstudio.export_settings import ExportSettings,export_figure
from teste.interfata.check_workspace import wait_for

def redraw(s):
    s.render_timer.stop();s.render()
    assert 'status' not in s.metrics,s.metrics

def check():
    app=Q.QApplication.instance() or Q.QApplication([])
    root=Path.home()/'Desktop/Lecroy & Ansys DDR3 & PCIe/Lecroy/PCIe'
    s=Studio();restored=Studio()
    try:
        signals=[load_signal(next((root/n/(n.upper()+' DATA')).glob('*.CSV'))) for n in ('rx','tx')]
        for d in signals:s.add_signal(d)
        s.list.setCurrentRow(0);s.mode.setCurrentText('Eye diagram');s.eye_colors.setCurrentText('Densitati originale')
        s.eye_zero_time.setChecked(False);s.eye_zero_voltage.setChecked(False)
        s.channel_fine_eye.setChecked(False);redraw(s)
        before=deepcopy(s.metrics);raw=native_grid(signals[0])['hist'].copy()
        s.channel_cleanup.setChecked(True);s.channel_cleanup_strength.setValue(60);s.channel_resolution.setCurrentIndex(1);redraw(s)
        assert safe_json(before)==safe_json(s.metrics),'Visual filter changed metrics'
        np.testing.assert_array_equal(raw,native_grid(signals[0])['hist'])
        assert not signals[1].eye_cleanup
        assert 'limita inferioara' in s.validation_banner.text()
        assert s.ax.get_ylim()[0]<native_grid(signals[0])['ye'][0]
        assert s.ax.images[0].get_array().shape==(2048,1024,4)
        s.apply_clean_eye_preset();redraw(s)
        assert signals[0].line_width==.6 and signals[0].eye_background==25
        assert signals[0].eye_cleanup_mode=='Contur curat'
        assert safe_json(before)==safe_json(s.metrics)
        s.channel_cleanup_strength.setValue(60)
        s.list.setCurrentRow(1);assert not s.channel_cleanup.isChecked()
        s.channel_cleanup.setChecked(True);s.channel_cleanup_strength.setValue(35)
        assert signals[0].eye_cleanup_strength==60
        redraw(s)
        result=Path('teste/rezultate/claritate_eye');result.mkdir(parents=True,exist_ok=True)
        export_figure(s.figure,result/'tx_ui.png',ExportSettings(width=1500,height=900,dpi=150))
        payload=s.session_payload();assert payload['sources'][0]['eye_cleanup_strength']==60
        restored.load_session_payload(payload)
        wait_for(app,lambda:not restored.loading and len(restored.signals)==2)
        assert restored.signals[0].eye_cleanup_strength==60
        assert restored.signals[0].eye_cleanup_mode=='Contur curat'
        assert restored.signals[0].eye_background==25
        assert restored.signals[1].eye_cleanup_strength==35
        assert all(d.eye_cleanup for d in restored.signals)
        s.ax.set_xlim(-1,6);s.ax.set_ylim(-.18,.29)
        limits=(s.ax.get_xlim(),s.ax.get_ylim())
        s.channel_cleanup_strength.setValue(75);redraw(s)
        np.testing.assert_allclose(s.ax.get_xlim(),limits[0])
        np.testing.assert_allclose(s.ax.get_ylim(),limits[1])
        s.eye_colors.setCurrentText('Comparatie clara CH');s.channel_eye_heatmap.setChecked(True)
        s.eye_overlay.setChecked(True);redraw(s)
        assert len(s.ax.images)==2
        s.render_style.setCurrentText('Celule exacte');redraw(s)
        assert not s.ax.images,'Exact cells must bypass clarity image'
        print('CLARITY UI OK: real RX/TX, raw metrics, source warning, image budget, independent settings, session fields, export and exact-cell bypass.')
    finally:
        s.close();restored.close();app.processEvents()

if __name__=='__main__':check()
