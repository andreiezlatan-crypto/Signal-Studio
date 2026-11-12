"""Touchstone/S-parameter interpretation tab."""
from pathlib import Path
import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets as Q
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from .sparameter import load_sparameter_file


class SParameterTab(Q.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent); self.data=None; self.base_summary=""; self.line_color="#35c9dc"; self.secondary_color="#ff9d5c"
        root=Q.QVBoxLayout(self)
        controls=Q.QHBoxLayout(); root.addLayout(controls)
        self.open_button=Q.QPushButton("Încarcă Touchstone (.sNp)"); controls.addWidget(self.open_button)
        self.parameter=Q.QComboBox(); controls.addWidget(self.parameter)
        self.view=Q.QComboBox(); self.view.addItems(["Magnitudine (dB)","Fază (°)","Real / Imaginare"]); controls.addWidget(self.view)
        self.guide=Q.QCheckBox("Ghidaj minim / prag"); self.guide.setChecked(True); controls.addWidget(self.guide)
        self.threshold=Q.QDoubleSpinBox(); self.threshold.setRange(-300,100); self.threshold.setValue(-20); self.threshold.setSuffix(" dB"); controls.addWidget(self.threshold)
        controls.addStretch()
        style=Q.QGroupBox("Personalizare grafic activ")
        style_form=Q.QFormLayout(style)
        self.line_width=self._spin(0.25,10,1.5,0.25," px"); style_form.addRow("Grosime linie",self.line_width)
        colours=Q.QHBoxLayout(); self.line_button=self._color_button("Linie",self.line_color); self.secondary_button=self._color_button("A doua linie",self.secondary_color); colours.addWidget(self.line_button); colours.addWidget(self.secondary_button); colours.addStretch(); style_form.addRow("Culori",colours)
        axes=Q.QHBoxLayout(); self.x_auto=Q.QCheckBox("X automat"); self.x_auto.setChecked(True); self.x_min=self._spin(-1e6,1e6,0,0.1," GHz"); self.x_max=self._spin(-1e6,1e6,0,0.1," GHz"); axes.addWidget(self.x_auto); axes.addWidget(Q.QLabel("min")); axes.addWidget(self.x_min); axes.addWidget(Q.QLabel("max")); axes.addWidget(self.x_max); style_form.addRow("Limite X",axes)
        yaxes=Q.QHBoxLayout(); self.y_auto=Q.QCheckBox("Y automat"); self.y_auto.setChecked(True); self.y_min=self._spin(-1000,1000,-50,1," dB"); self.y_max=self._spin(-1000,1000,0,1," dB"); yaxes.addWidget(self.y_auto); yaxes.addWidget(Q.QLabel("min")); yaxes.addWidget(self.y_min); yaxes.addWidget(Q.QLabel("max")); yaxes.addWidget(self.y_max); style_form.addRow("Limite Y",yaxes)
        fonts=Q.QHBoxLayout(); self.axis_font=self._spin(6,40,10,1," pt"); self.legend_font=self._spin(6,40,9,1," pt"); self.title_font=self._spin(6,40,12,1," pt"); fonts.addWidget(Q.QLabel("axe")); fonts.addWidget(self.axis_font); fonts.addWidget(Q.QLabel("legendă")); fonts.addWidget(self.legend_font); fonts.addWidget(Q.QLabel("titlu")); fonts.addWidget(self.title_font); fonts.addStretch(); style_form.addRow("Fonturi",fonts)
        self.reset_style=Q.QPushButton("Reset stil"); style_form.addRow("",self.reset_style)
        line_options=Q.QHBoxLayout(); self.line_style=Q.QComboBox(); self.line_style.addItems(["linie continuă","-- întreruptă",": punctată","-. alternată"]); line_options.addWidget(self.line_style); self.show_markers=Q.QCheckBox("markere pe linie"); line_options.addWidget(self.show_markers); self.marker_style=Q.QComboBox(); self.marker_style.addItems(["o cerc","s pătrat","^ triunghi","x X",". punct"]); line_options.addWidget(self.marker_style); self.marker_size=self._spin(1,16,3,0.5," pt"); line_options.addWidget(self.marker_size); line_options.addStretch(); style_form.addRow("Stil linie",line_options)
        view_options=Q.QHBoxLayout(); self.show_cursor=Q.QCheckBox("marker la frecvență"); self.cursor_freq=self._spin(0,1e6,0,0.1," GHz"); view_options.addWidget(self.show_cursor); view_options.addWidget(self.cursor_freq); self.show_grid=Q.QCheckBox("grilă"); self.show_grid.setChecked(True); view_options.addWidget(self.show_grid); self.show_legend=Q.QCheckBox("legendă"); self.show_legend.setChecked(True); view_options.addWidget(self.show_legend); view_options.addStretch(); style_form.addRow("Markere și afișare",view_options)
        root.addWidget(style)
        self.summary=Q.QLabel("Încarcă un fișier .s1p/.s2p/.sNp pentru interpretare."); root.addWidget(self.summary)
        self.figure=Figure(figsize=(10,6),layout="constrained"); self.canvas=FigureCanvasQTAgg(self.figure); root.addWidget(self.canvas,1)
        self.open_button.clicked.connect(self.open_file); self.parameter.currentIndexChanged.connect(self.render)
        self.view.currentIndexChanged.connect(self.render); self.guide.toggled.connect(self.render); self.threshold.valueChanged.connect(self.render)
        for control in (self.line_width,self.x_min,self.x_max,self.y_min,self.y_max,self.axis_font,self.legend_font,self.title_font): control.valueChanged.connect(self.render)
        for control in (self.line_style,self.show_markers,self.marker_style,self.marker_size,self.show_cursor,self.cursor_freq,self.show_grid,self.show_legend):
            (control.currentIndexChanged if isinstance(control,Q.QComboBox) else control.toggled if isinstance(control,Q.QCheckBox) else control.valueChanged).connect(self.render)
        self.x_auto.toggled.connect(self.render); self.y_auto.toggled.connect(self.render); self.line_button.clicked.connect(lambda:self.choose_color(False)); self.secondary_button.clicked.connect(lambda:self.choose_color(True)); self.reset_style.clicked.connect(self.reset_plot_style)

    @staticmethod
    def _spin(minimum, maximum, value, step, suffix):
        box=Q.QDoubleSpinBox(); box.setRange(minimum,maximum); box.setDecimals(2 if step<1 else 0); box.setSingleStep(step); box.setValue(value); box.setSuffix(suffix); box.setKeyboardTracking(False); return box

    def _color_button(self, text, color):
        button=Q.QPushButton(text); button.setStyleSheet(f"background:{color}; color:#06111b; font-weight:600;"); return button

    def choose_color(self, secondary):
        current=self.secondary_color if secondary else self.line_color
        color=Q.QColorDialog.getColor(QtGui.QColor(current),self,"Alege culoarea liniei")
        if not color.isValid(): return
        value=color.name()
        if secondary: self.secondary_color=value; self.secondary_button.setStyleSheet(f"background:{value}; color:#06111b; font-weight:600;")
        else: self.line_color=value; self.line_button.setStyleSheet(f"background:{value}; color:#06111b; font-weight:600;")
        self.render()

    def reset_plot_style(self):
        self.line_width.setValue(1.5); self.x_auto.setChecked(True); self.y_auto.setChecked(True); self.axis_font.setValue(10); self.legend_font.setValue(9); self.title_font.setValue(12); self.line_style.setCurrentIndex(0); self.show_markers.setChecked(False); self.marker_style.setCurrentIndex(0); self.marker_size.setValue(3); self.show_cursor.setChecked(False); self.show_grid.setChecked(True); self.show_legend.setChecked(True)
        self.line_color="#35c9dc"; self.secondary_color="#ff9d5c"; self.line_button.setStyleSheet(f"background:{self.line_color}; color:#06111b; font-weight:600;"); self.secondary_button.setStyleSheet(f"background:{self.secondary_color}; color:#06111b; font-weight:600;"); self.render()

    def open_file(self):
        path,_=Q.QFileDialog.getOpenFileName(self,"Încarcă S-parameters","","Touchstone/CSV (*.s*p *.S*P *.csv);;Toate (*)")
        if not path:return
        self.load_path(path)

    def load_path(self, path):
        try:
            self.data=load_sparameter_file(path); self.parameter.clear()
            for row,col in self.data.available_parameters:self.parameter.addItem(self.data.label(row,col),(row,col))
            detected=", ".join(self.data.label(row,col) for row,col in self.data.available_parameters)
            self.base_summary=f"{Path(path).name} · {len(self.data.frequency_hz)} puncte · {self.data.nports} porturi · Z0={self.data.z0:g} Ω · format {self.data.data_format.upper()} · detectate: {detected}"
            self.cursor_freq.setRange(float(np.min(self.data.frequency_hz)/1e9),float(np.max(self.data.frequency_hz)/1e9)); self.cursor_freq.setValue(float(np.min(self.data.frequency_hz)/1e9))
            self.summary.setText(self.base_summary)
            self.render()
        except Exception as exc: Q.QMessageBox.warning(self,"S-parameters",str(exc))

    def render(self):
        if self.data is None or self.parameter.currentData() is None:return
        self.figure.clear(); ax=self.figure.add_subplot(111); row,col=self.parameter.currentData()
        freq=self.data.frequency_hz; values=self.data.values[:,row,col]; mode=self.view.currentIndex()
        line_style=["-","--",":","-."][self.line_style.currentIndex()]; marker=["o","s","^","x","."][self.marker_style.currentIndex()] if self.show_markers.isChecked() else None
        if mode==0:
            y=20*np.log10(np.maximum(np.abs(values),1e-15)); ax.plot(freq/1e9,y,color=self.line_color,lw=self.line_width.value(),ls=line_style,marker=marker,markersize=self.marker_size.value(),markevery=max(1,len(freq)//45),label=self.parameter.currentText()+" magnitude")
            if self.guide.isChecked():
                level=self.threshold.value(); ax.axhline(level,color="#ffbd66",ls="--",lw=1,label=f"prag {level:g} dB")
                index=int(np.argmin(y)); ax.axvline(freq[index]/1e9,color="#ff6b8a",ls=":",lw=1,label=f"min {freq[index]/1e9:g} GHz / {y[index]:.3g} dB")
                ax.scatter([freq[index]/1e9],[y[index]],color="#ff6b8a",zorder=5)
                self.summary.setText(self.base_summary+f" · minim {freq[index]/1e9:g} GHz: {y[index]:.3g} dB")
            ax.set_ylabel("Magnitude (dB)")
        elif mode==1:
            y=np.unwrap(np.angle(values))*180/np.pi; ax.plot(freq/1e9,y,color=self.line_color,lw=self.line_width.value(),ls=line_style,marker=marker,markersize=self.marker_size.value(),markevery=max(1,len(freq)//45),label=self.parameter.currentText()+" phase"); ax.set_ylabel("Fază (°)")
        else:
            y=values.real; ax.plot(freq/1e9,y,label="Real",color=self.line_color,lw=self.line_width.value(),ls=line_style,marker=marker,markersize=self.marker_size.value(),markevery=max(1,len(freq)//45)); ax.plot(freq/1e9,values.imag,label="Imaginar",color=self.secondary_color,lw=self.line_width.value(),ls=line_style,marker=marker,markersize=self.marker_size.value(),markevery=max(1,len(freq)//45)); ax.set_ylabel("Coeficient complex")
        if self.show_cursor.isChecked() and len(freq):
            idx=int(np.argmin(np.abs(freq/1e9-self.cursor_freq.value()))); cursor_y=float(y[idx]) if np.ndim(y)==1 else 0.; ax.axvline(freq[idx]/1e9,color="#f5d76e",ls=":",lw=1.2,label=f"marker {freq[idx]/1e9:g} GHz"); ax.scatter([freq[idx]/1e9],[cursor_y],s=42,color="#f5d76e",edgecolors="#1a1a1a",zorder=8); ax.annotate(f"{freq[idx]/1e9:g} GHz\n{cursor_y:.3g}",(freq[idx]/1e9,cursor_y),xytext=(8,8),textcoords="offset points",fontsize=max(7,self.axis_font.value()-1),color="#f5d76e")
        ax.set_xlabel("Frecvență (GHz)",fontsize=self.axis_font.value()); ax.tick_params(axis="both",labelsize=self.axis_font.value())
        ax.set_title(self.parameter.currentText(),fontsize=self.title_font.value())
        if self.show_grid.isChecked(): ax.grid(True,which="both",alpha=.25)
        if self.show_legend.isChecked(): ax.legend(loc="best",fontsize=self.legend_font.value())
        if self.x_auto.isChecked(): ax.set_xlim(float(freq[0]/1e9),float(freq[-1]/1e9))
        else: ax.set_xlim(self.x_min.value(),self.x_max.value())
        if not self.y_auto.isChecked(): ax.set_ylim(self.y_min.value(),self.y_max.value())
        self.canvas.draw_idle()
