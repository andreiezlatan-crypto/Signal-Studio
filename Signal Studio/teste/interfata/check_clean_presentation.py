"""Clean presets, independent export controls and unchanged waveform populations."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.signal_studio import Studio
from signalstudio.analysis_core import load_signal
from signalstudio.export_settings import ExportSettings,export_figure


def check():
    app=Q.QApplication.instance() or Q.QApplication([]);s=Studio()
    root=Path(__file__).resolve().parents[2];out=root/'teste/rezultate/aspect';out.mkdir(parents=True,exist_ok=True)
    try:
        s.resize(1450,1000);s.show()
        data=load_signal(root/'examples/eye_grid.csv',kind='eye');s.add_signal(data)
        t,v,w=data.t.copy(),data.v.copy(),data.w.copy()
        s.plot_presentation.preset.setCurrentText('Curat: grafic și axe');s.render_timer.stop();s.render();app.processEvents()
        assert len(s.figure.axes)==1 and not s.ax.title.get_visible()
        assert s.ax.get_legend() is None or not s.ax.get_legend().get_visible()
        assert s.figure._ss_hidden_colorbars
        s.grab().save(str(out/'clean_single_graph.png'))
        state=s.session_payload();assert not state['view']['presentation']['colorbar']
        figure=s.figure;save=figure.savefig
        def inspect(*args,**kwargs):
            assert len(figure.axes)==2 and figure.axes[-1].get_visible()
            assert s.ax.title.get_visible()
            return save(*args,**kwargs)
        with patch.object(figure,'savefig',side_effect=inspect):
            export_figure(figure,out/'single_export_with_colorbar.png',ExportSettings(width=1600,height=1000),s.export_report_context())
        assert len(s.figure.axes)==1 and not s.ax.title.get_visible()
        for preset in ('Cu legendă fixă','Cu bară de culori','Complet'):
            s.plot_presentation.preset.setCurrentText(preset);s.render_timer.stop();s.render()
            if preset=='Cu legendă fixă':assert s.ax.get_legend()._loc==1
        np.testing.assert_array_equal(data.t,t);np.testing.assert_array_equal(data.v,v);np.testing.assert_array_equal(data.w,w)
        print('CLEAN PRESENTATION OK: presets, hidden colorbar restored only for export, original data unchanged.')
    finally:s.close();app.processEvents()


if __name__=='__main__':check()
