"""Real Qt workspace, eye comparison/export and custom shifted-axis labels."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.signal_studio import Studio
from signalstudio.studio_workspace import StudioWorkspaceWindow
from signalstudio.analysis_core import load_signal
from signalstudio.analysis_compare import ComparisonDialog
from signalstudio.workspace_tools import export_batch


def check():
    app=Q.QApplication.instance() or Q.QApplication([])
    out=Path(__file__).resolve().parents[1]/'rezultate'/'comparatie_eye';out.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as temporary:
        root=Path(temporary);w=StudioWorkspaceWindow(Studio,tools_directory=root/'recovery')
        w.resize(1700,1000);w.show();errors=[]
        for panel in w.panels:panel.studio.error=lambda error:errors.append(str(error))
        dialog=None
        try:
            for label,amplitude,role in [('Measured',.4,'Masurat'),('Simulated',.15,'Simulat')]:
                x=np.linspace(-62.5,62.5,64);y=np.linspace(-amplitude,amplitude,48)
                h=np.exp(-((y[:,None]-amplitude*.6*np.cos(x[None,:]/125*2*np.pi))/(amplitude*.08))**2)*100
                h+=h[::-1];h[h<.001]=0
                path=root/(label+'.csv')
                path.write_text('Time [ps],Voltage [V],Population\n'+''.join(f'{t},{v},{count}\n' for v,row in zip(y,h) for t,count in zip(x,row)))
                if '--real' in sys.argv:
                    base=Path('/Users/andrei/Desktop/Materiale Articol Conferinta/data')
                    path=(base/'PCIe/rx/RX DATA/RXEye--Trace--00000.XMLper--00000.CSV' if role=='Masurat' else
                          base/'DATE CSV SIMULARI/ANSYS DUPA POPULARIZARE/RX/rx -corect_eye_population.csv')
                data=load_signal(path,kind='eye',name=label);data.role=role;w.active.studio.add_signal(data)
            s=w.active.studio;s.ui.setValue(125);s.xunit.setCurrentText('ps');s.yunit.setCurrentText('mV')
            s.xlabel.setText('Time');s.ylabel.setText('Voltage');s.eye_zero_time.setChecked(True);s.eye_zero_voltage.setChecked(True)
            s.set_eye_time_shift(62.5e-12);s.render_timer.stop();s.render();s.canvas.draw()
            assert not errors,errors
            assert s.ax.get_xlabel()=='Time [ps]',s.ax.get_xlabel()
            assert s.ax.get_ylabel()=='Voltage [mV]',s.ax.get_ylabel()
            original=s.selected().v.copy();shift=s.eye_time_shift_s
            dialog=ComparisonDialog(w);dialog.resize(1250,900);dialog.show();app.processEvents()
            for mode in ('Suprapus','Separat'):
                dialog.mode.setCurrentText(mode);dialog.canvas.draw();app.processEvents()
                assert dialog.export.isEnabled(),dialog.summary.text()
                dialog.canvas.figure.savefig(out/(('real_' if '--real' in sys.argv else '')+mode+'.png'),dpi=130)
                for suffix in ('png','pdf','svg'):
                    path=root/(mode+'.'+suffix);dialog.canvas.figure.savefig(path);assert path.stat().st_size>1000
            dialog.grab().save(str(out/'dialog.png'))
            folder=export_batch(w,root,[w.active],pair=tuple(s.signals),size=(1000,700),dpi=100)
            manifest=json.loads((folder/'manifest.json').read_text())
            assert manifest['comparison']['view']=='Eye diagram'
            assert manifest['comparison']['rmse'] is None
            assert 'diferenta.png' not in manifest['files']
            assert (folder/'comparatie_suprapusa.png').is_file()
            assert (folder/'comparatie_separata.png').is_file()
            assert (folder/'raport.pdf').stat().st_size>1000
            assert s.eye_time_shift_s==shift
            np.testing.assert_array_equal(s.selected().v,original)
            assert s.ax.get_xlabel()=='Time [ps]'
            assert s.ax.get_ylabel()=='Voltage [mV]'
            assert not errors,errors
            print('EYE COMPARISON GUI OK: source selection, shared axes, absolute voltage, PNG/PDF/SVG, batch, shifted custom labels and unchanged data.')
        finally:
            if dialog is not None:dialog.close()
            w.close();app.processEvents()


if __name__=='__main__':check()
