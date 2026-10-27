"""Real WRITE import, manual limits and export/report metric registration."""
from teste.data_sources import population
from pathlib import Path
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.signal_studio import Studio
from signalstudio.studio_workspace import StudioWorkspaceWindow
from signalstudio.analysis_core import load_signal
from signalstudio.studio_workspace import LABELS, DEFINITIONS
from signalstudio.export_report import measurement_rows

def check():
    app=Q.QApplication.instance() or Q.QApplication([]);w=StudioWorkspaceWindow(Studio)
    try:
        w.show();s=w.panel(1).studio
        p=population('WRITE')
        s.add_signal(load_signal(p));s.render_timer.stop();s.render();app.processEvents()
        m=s.metrics
        np.testing.assert_allclose(m['eye_height_3sigma_v'],.6672600986476324,rtol=1e-10)
        assert m['eye_total_population']==8388576
        assert '40-60%' in m['eye_statistics_method']
        assert m['eye_width_3sigma_s'] is None
        assert 'Rezolutie X insuficienta' in m['eye_timing_status']
        assert m['eye_rise_20_80_s'] is None
        for key in ['eye_height_3sigma_v','eye_width_3sigma_s','eye_opening_factor','eye_rise_20_80_s']:
            assert key in LABELS and key in DEFINITIONS
        assert len(measurement_rows(s.export_report_context(),'custom',['eye_height_3sigma_v'],True))==1
        s.ax.set_xlim(.5,2.);s.ax.set_ylim(.2,1.7);app.processEvents()
        original_limits=s.ax.get_xlim(),s.ax.get_ylim()
        s.render_timer.stop();s.render();app.processEvents()
        np.testing.assert_allclose([s.ax.get_xlim(),s.ax.get_ylim()],original_limits)
        assert s.report()['metrics']['eye_height_3sigma_v']==m['eye_height_3sigma_v']
        out=Path(__file__).resolve().parents[2]/'teste/rezultate/masuratori_ansys/write';out.mkdir(parents=True,exist_ok=True)
        s.reset_view();app.processEvents()
        w.grab().save(str(out/'signal_studio_write_corectat.png'))
        print('WRITE GUI OK: real import, 40-60%, 8M counts, statistical width, definitions, report and persistent manual axes.')
    finally:w.close();app.processEvents()

if __name__=='__main__':check()
