"""Per-channel visibility envelope for relative eye-density colours."""
import numpy as np
from matplotlib import colormaps
from PySide6 import QtCore, QtGui, QtWidgets as Q
from .eye_tone import BAND_FIELDS, BAND_CENTERS, band_visibility


class DensityGradient(Q.QWidget):
    def __init__(self, studio):
        super().__init__(); self.studio = studio; self.setMinimumHeight(32)
        studio.cmap.currentIndexChanged.connect(lambda *_:self.update())

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        rect = self.rect().adjusted(1, 3, -1, -3)
        painter.fillRect(rect, QtGui.QColor('#18212c'))
        palette = colormaps[self.studio.cmap.currentText()]
        levels = [slider.value()/100 for slider in self.studio.eye_band_sliders.values()]
        samples = np.linspace(0, 1, 129); alpha = band_visibility(samples, levels)
        gradient = QtGui.QLinearGradient(float(rect.left()), 0., float(rect.right()), 0.)
        for value, visibility in zip(samples, alpha):
            r, g, b, _ = palette(value)
            gradient.setColorAt(float(value), QtGui.QColor.fromRgbF(r, g, b, float(visibility)))
        painter.fillRect(rect, QtGui.QBrush(gradient))
        painter.setPen(QtGui.QColor('#597087')); painter.drawRect(rect)
        for position in BAND_CENTERS:
            x = int(rect.left()+position*rect.width()); painter.drawLine(x, rect.bottom()-5, x, rect.bottom())


def build_density_controls(studio):
    body = Q.QWidget(); form = Q.QFormLayout(body)
    form.setRowWrapPolicy(Q.QFormLayout.WrapAllRows)
    studio.eye_band_sliders = {}; studio.eye_band_values = {}; swatches = []
    labels = ('Densitate foarte mica', 'Densitate mica', 'Densitate medie', 'Densitate mare', 'Densitate maxima')
    studio.eye_band_gradient = DensityGradient(studio); form.addRow(studio.eye_band_gradient)
    hint = Q.QLabel('Vizibilitate pe culori: 0% ascuns, 100% complet. Grupele urmeaza intensitatea afisata dupa contrast si expunere.'); hint.setWordWrap(True); form.addRow(hint)
    for field, label, position in zip(BAND_FIELDS, labels, BAND_CENTERS):
        row = Q.QWidget(); layout = Q.QHBoxLayout(row); layout.setContentsMargins(0, 0, 0, 0)
        swatch = Q.QLabel(); swatch.setFixedSize(18, 18); swatches.append((swatch, position)); layout.addWidget(swatch)
        slider = Q.QSlider(QtCore.Qt.Horizontal); slider.setRange(0, 100); slider.setValue(100)
        slider.setAccessibleName(label); slider.setToolTip('Vizibilitate vizuala: 0% ascuns, 100% complet. Nu modifica masuratorile.')
        spin = Q.QSpinBox(); spin.setRange(0, 100); spin.setValue(100); spin.setSuffix(' %'); spin.setKeyboardTracking(False)
        spin.setAccessibleName(label)
        slider.valueChanged.connect(spin.setValue); spin.valueChanged.connect(slider.setValue)
        slider.valueChanged.connect(studio.change_channel_style)
        studio.eye_band_sliders[field] = slider; studio.eye_band_values[field] = spin
        layout.addWidget(slider, 1); layout.addWidget(spin); form.addRow(label, row)
    reset = Q.QPushButton('Toate densitatile la 100%'); reset.clicked.connect(studio.reset_eye_bands); form.addRow(reset)
    def update_swatches(*_):
        palette = colormaps[studio.cmap.currentText()]
        for swatch, position in swatches:
            colour = QtGui.QColor.fromRgbF(*map(float, palette(position)[:3])).name()
            swatch.setStyleSheet(f'background: {colour}; border-radius: 4px;')
        studio.eye_band_gradient.update()
    studio.cmap.currentIndexChanged.connect(update_swatches); update_swatches()
    return body
