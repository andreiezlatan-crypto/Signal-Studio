"""Native eye-window dialog and auto-centred, UI-independent RX reimport."""
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.signal_studio import Studio
from signalstudio.eye_window_dialog import EyeWindowDialog
from signalstudio.eye_window import crop_eye, suggest_window
from signalstudio.analysis_core import load_signal


def check():
    app=Q.QApplication.instance() or Q.QApplication([]);studio=Studio()
    root=Path(__file__).resolve().parents[2];out=root/'teste/rezultate/decupare_eye';out.mkdir(parents=True,exist_ok=True)
    try:
        base=next(folder for folder in (Path.home()/'Desktop').glob('Lecroy & Ansys*') if (folder/'Lecroy/PCIe/rx/RX DATA/RXEye--Trace--00000.XMLper--00000.CSV').exists())
        source=load_signal(base/'Lecroy/PCIe/rx/RX DATA/RXEye--Trace--00000.XMLper--00000.CSV');studio.add_signal(source)
        studio.render_timer.stop();studio.render();ui=studio.ui.value();original=source.w.copy()
        dialog=EyeWindowDialog(studio);dialog.show();app.processEvents();dialog.grab().save(str(out/'decupare_dialog.png'))
        assert dialog.fields['xmin_s'].value()<dialog.fields['xmax_s'].value();dialog.close()
        suggestion=suggest_window(source)
        with TemporaryDirectory() as folder:
            dest=Path(folder)/'rx.csv';crop_eye(source,dest,xmin_s=suggestion['xmin_s'],xmax_s=suggestion['xmax_s'])
            loaded=load_signal(dest);studio.add_signal(loaded);studio.eye_overlay.setChecked(False);studio.reset_view();app.processEvents()
            assert studio.ui.value()==ui,'Cropping invented a physical UI'
            np.testing.assert_array_equal(source.w,original)
            span=(studio.ax.get_xlim()[1]-studio.ax.get_xlim()[0])*1e-9
            np.testing.assert_allclose(span,suggestion['geometric_period_s'])
            studio.canvas.draw();studio.grab().save(str(out/'rx_un_ochi_studio.png'))
            assert 'status' not in studio.metrics,studio.metrics
        print('EYE WINDOW GUI OK: real RX detection, exact crop reimport, single-eye bounds, unchanged UI and original data.')
    finally:studio.close();app.processEvents()


if __name__=='__main__':check()
