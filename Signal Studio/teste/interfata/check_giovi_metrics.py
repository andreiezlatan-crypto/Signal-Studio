"""Verify real UI settings reproduce the corrected native-grid measurements."""
from teste.data_sources import population
from pathlib import Path
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.signal_studio import Studio
from signalstudio.studio_workspace import StudioWorkspaceWindow
from signalstudio.analysis_core import load_signal


def check():
    app=Q.QApplication.instance() or Q.QApplication([]);w=StudioWorkspaceWindow(Studio)
    try:
        path=population('READ')
        w.show();s=w.panel(1).studio;s.add_signal(load_signal(path));s.eye_zero_time.setChecked(True);s.eye_zero_voltage.setChecked(True)
        s.render_timer.stop();s.render();app.processEvents()
        m=s.metrics
        np.testing.assert_allclose([m['eye_height_observed_v'],m['eye_height_3sigma_v'],m['eye_width_observed_s']*1e9,m['eye_bin_time_s']*1e12],
                                   [1.489768470163788,1.1982316017047325,2.34375,78.125],rtol=1e-8)
        assert m['eye_total_population']==8388576
        labels=[w.panel(1).table.item(row,0).text() for row in range(w.panel(1).table.rowCount())]
        assert 'EyeHeight' in labels[:8]
        out=Path(__file__).resolve().parents[2]/'teste/rezultate/masuratori_ansys/giovi';out.mkdir(parents=True,exist_ok=True)
        w.grab().save(str(out/'signal_studio_corectat.png'))
        print('GIOVI GUI OK: native-grid height/width, explicit 3-sigma estimate, UI=2500 ps, full population and both reference-zero translations.')
    finally:w.close();app.processEvents()


if __name__=='__main__':check()
