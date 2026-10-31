"""Hide only the density-fading note, keeping fading, metrics and temporal scope."""
from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
from unittest.mock import patch
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.analysis_core import load_signal
from signalstudio.signal_studio import Studio, safe_json
from signalstudio.export_settings import ExportSettings, export_figure
from teste.interfata.check_workspace import wait_for


def redraw(s):
    s.render_timer.stop(); s.render(); assert 'status' not in s.metrics, s.metrics


def notice(s):
    return any('Vizibilitate pe densitati modificata' in x.get_text() for x in s.ax.texts)


def main():
    app=Q.QApplication.instance() or Q.QApplication([]);s=Studio();loaded=Studio()
    try:
        s.add_signal(load_signal('examples/eye_grid.csv'));s.clear_eye_64.click()
        s.eye_band_sliders['eye_band_rare'].setValue(10);redraw(s);assert notice(s)
        metrics=deepcopy(s.metrics)
        s.show_density_notice.setChecked(False);redraw(s)
        assert not notice(s) and s.selected().eye_band_rare==10 and safe_json(metrics)==safe_json(s.metrics)
        loaded.load_session_payload(s.session_payload());wait_for(app,lambda:not loaded.loading and len(loaded.signals)==1)
        redraw(loaded);assert not loaded.show_density_notice.isChecked() and not notice(loaded)
        with TemporaryDirectory() as folder:
            save=s.figure.savefig
            def verify(*args,**kwargs):
                assert not notice(s);return save(*args,**kwargs)
            with patch.object(s.figure,'savefig',side_effect=verify):
                export_figure(s.figure,Path(folder)/'hidden.png',ExportSettings(width=1400,height=900))
            p=Path(folder)/'wave.csv';t=np.arange(0,1e-6,.05e-9)
            np.savetxt(p,np.column_stack((t,np.sin(np.pi*t/2e-9))),delimiter=',',header='Time_s,Voltage_V',comments='')
            s.add_signal(load_signal(p));s.ui.setValue(2000);s.clear_eye_64.click()
            s.eye_band_sliders['eye_band_rare'].setValue(10);redraw(s)
            assert not notice(s) and any(x.get_gid()=='display_persistence_scope' for x in s.ax.texts)
        s.show_density_notice.setChecked(True);redraw(s);assert notice(s)
        print('Density notice OK: hide/show, export, saved setting, fading/metrics unchanged and temporal scope retained.')
    finally:s.close();loaded.close()


if __name__=='__main__':main()
