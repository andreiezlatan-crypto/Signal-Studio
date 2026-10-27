"""Help navigation, contextual entry, modal ownership and TXT export smoke check."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from PySide6 import QtWidgets as Q, QtCore
from signalstudio.signal_studio import Studio, ImportDialog
from signalstudio.export_dialog import ExportDialog
from signalstudio.export_settings import ExportSettings


def check():
    app=Q.QApplication.instance() or Q.QApplication([])
    root=Path(__file__).resolve().parents[2]
    window=Studio();window.show();app.processEvents()
    assert all(not action.icon().isNull() for action in window.toolbar._actions.values())
    window.ui.setFocus();app.processEvents();window.show_help(context=True)
    help_window=window.help_window;app.processEvents()
    assert help_window.search.text()=="Unit interval UI (ps)"
    assert "Unit interval UI" in help_window.browser.toPlainText()
    help_window.search.setText("export transparent");app.processEvents()
    assert help_window.results.count()>0
    help_window.results.setCurrentRow(0)
    assert "transparent" in help_window.browser.toPlainText().casefold()
    help_window.search.setText("țară fără rezultate xyz123")
    assert help_window.results.count()==0
    assert "Niciun rezultat" in help_window.browser.toPlainText()
    help_window.search.setText("jitter RMS")
    assert help_window.results.count()>0
    with TemporaryDirectory() as folder:
        output=Path(folder)/"ghid.txt"
        with patch.object(Q.QFileDialog,"getSaveFileName",return_value=(str(output),"Text")):
            help_window.save_guide()
        assert "Factor Q estimat" in output.read_text()
        assert "Timp/div" in output.read_text()
    out=root/"teste"/"rezultate"/"ajutor";out.mkdir(parents=True,exist_ok=True)
    help_window.grab().save(str(out/"help_preview.png"))
    help_window.close()
    # The help window must be a child of an active modal, otherwise Qt blocks it.
    for dialog,query in ((ImportDialog(root/"examples/waveform_data.csv",window),"IMPORTUL IN ANALIZOR"),
                         (ExportDialog(ExportSettings(),window),"Export: fiecare setare")):
        dialog.setWindowModality(QtCore.Qt.ApplicationModal);dialog.show();app.processEvents()
        box=dialog.findChild(Q.QDialogButtonBox)
        box.button(Q.QDialogButtonBox.Help).click();app.processEvents()
        assert window.help_window.parentWidget() is dialog
        assert query in window.help_window.search.text()
        assert window.help_window.results.count()>0
        window.help_window.close();dialog.close()
    window.show_help();app.processEvents()
    assert window.help_window.parentWidget() is window
    assert window.help_window.results.count()>100
    window.help_window.close()
    # Check that the new theme fits a smaller desktop, including the action row.
    window.resize(1100,760);app.processEvents()
    assert window.size().width()==1100
    window.grab().save(str(out/"interface_1100x760.png"))
    window.close();app.processEvents()
    print("HELP GUI OK: contextual topics, search, no results, TXT, modal import/export, toolbar icons, smaller window.")


if __name__=="__main__":check()
