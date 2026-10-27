"""Fit-to-window or real-size preview of the exact exported image."""
from PySide6 import QtCore,QtWidgets as Q
from .localization import LocalizedComboBox


class PreviewImage(Q.QLabel):
    def __init__(self,pixmap):
        super().__init__();self.original=pixmap;self.zoom=None
        self.setAlignment(QtCore.Qt.AlignCenter);self.setSizePolicy(Q.QSizePolicy.Ignored,Q.QSizePolicy.Ignored)
        self.update_image()

    def update_image(self):
        if self.zoom is None:
            size=self.size()-QtCore.QSize(12,12)
            if size.width()>0 and size.height()>0:self.setPixmap(self.original.scaled(size,QtCore.Qt.KeepAspectRatio,QtCore.Qt.SmoothTransformation))
        else:self.setPixmap(self.original.scaled(self.original.size()*self.zoom,QtCore.Qt.KeepAspectRatio,QtCore.Qt.SmoothTransformation))

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if self.zoom is None:self.update_image()


class ExportPreview(Q.QDialog):
    def __init__(self,pixmap,settings,parent=None):
        super().__init__(parent);self.setWindowTitle('Previzualizare export')
        available=self.screen().availableGeometry();self.resize(min(1200,available.width()-60),min(850,available.height()-80))
        layout=Q.QVBoxLayout(self);row=Q.QHBoxLayout();layout.addLayout(row)
        zoom=LocalizedComboBox();zoom.addItem('Incadreaza',None)
        for label,value in [('50%',.5),('Marime reala (100%)',1.),('200%',2.)]:zoom.addItem(label,value)
        row.addWidget(zoom);row.addWidget(Q.QLabel(f'{settings.width} x {settings.height} px · {settings.dpi} DPI'),1)
        self.view=Q.QScrollArea();self.view.setWidgetResizable(True);self.image=PreviewImage(pixmap);self.view.setWidget(self.image);layout.addWidget(self.view,1)
        def change_zoom():
            self.image.zoom=zoom.currentData();fit=self.image.zoom is None
            self.view.setWidgetResizable(fit);self.image.setMinimumSize(1,1)
            if not fit:self.image.resize(self.image.original.size()*self.image.zoom)
            self.image.update_image()
        zoom.currentIndexChanged.connect(change_zoom)
        close=Q.QPushButton('Inchide');close.clicked.connect(self.accept);layout.addWidget(close)
