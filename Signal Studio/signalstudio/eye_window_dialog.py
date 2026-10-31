"""Select a physical eye interval and save a separate, centred copy."""
from pathlib import Path
from PySide6 import QtWidgets as Q
from .eye_window import crop_eye, suggest_window
from .axis_scales import ScaleSpinBox
from .localization import install_localization


class EyeWindowDialog(Q.QDialog):
    def __init__(self,studio):
        super().__init__(studio);self.studio=studio;self.data=studio.selected()
        self.setWindowTitle('Decupeaza un ochi din histograma');self.resize(650,520)
        outer=Q.QVBoxLayout(self)
        note=Q.QLabel('Salveaza o copie cu un singur interval X, pastrand tensiunile si Population din coloanele selectate. Nu scaleaza timpul si nu reconstruieste esantioane cronologice.');note.setWordWrap(True);outer.addWidget(note)
        form=Q.QFormLayout();outer.addLayout(form);self.fields={}
        for key,label in [('xmin_s','X minim sursa (ns)'),('xmax_s','X maxim sursa (ns)')]:
            box=ScaleSpinBox();box.setDecimals(9);box.setRange(-1e12,1e12);box.setKeyboardTracking(False);form.addRow(label,box);self.fields[key]=box
        from .signal_studio import TIME_SCALES
        shift=studio.eye_display_shift(self.data)[0]
        for box,value in zip(self.fields.values(),studio.ax.get_xlim()):box.setValue((value*TIME_SCALES[studio.xunit.currentText()]-shift-self.data.offset)*1e9)
        auto=Q.QPushButton('Detecteaza o fereastra de un ochi');auto.clicked.connect(self.detect);outer.addWidget(auto)
        self.zero=Q.QCheckBox('Centreaza timpul la zero (fara schimbarea duratei)');self.zero.setChecked(True);outer.addWidget(self.zero)
        self.open_result=Q.QCheckBox('Deschide rezultatul si incadreaza graficul');self.open_result.setChecked(True);outer.addWidget(self.open_result)
        self.status=Q.QLabel('Limitele sunt coordonatele originale ale sursei. UI-ul fizic trebuie confirmat separat din masurare/simulare.');self.status.setWordWrap(True);outer.addWidget(self.status)
        outer.addStretch();buttons=Q.QDialogButtonBox(Q.QDialogButtonBox.Save|Q.QDialogButtonBox.Cancel);outer.addWidget(buttons)
        buttons.accepted.connect(self.save);buttons.rejected.connect(self.reject)
        self.detect();install_localization().apply(self)

    def detect(self):
        try:
            result=suggest_window(self.data)
            for key,box in self.fields.items():box.setValue(result[key]*1e9)
            self.status.setText(f"Perioada geometrica: {result['geometric_period_s']*1e12:.6g} ps; {result['period_columns']} coloane reale. Nu este UI fizic confirmat.")
        except ValueError as exc:self.status.setText(str(exc))

    def save(self):
        path,_=Q.QFileDialog.getSaveFileName(self,'Salveaza decupajul separat',str(Path(self.data.path).with_name(Path(self.data.path).stem+'_un_ochi.csv')),'CSV (*.csv)')
        if not path:return
        if not Path(path).suffix:path+='.csv'
        try:
            crop_eye(self.data,path,**{key:box.value()*1e-9 for key,box in self.fields.items()},centre_zero=self.zero.isChecked())
            if self.open_result.isChecked():
                from .analysis_core import load_signal
                self.studio.eye_time_shift_s=0.
                self.studio.add_signal(load_signal(path));self.studio.eye_overlay.setChecked(False);self.studio.reset_view()
            self.accept()
        except Exception as exc:self.status.setText(str(exc))
