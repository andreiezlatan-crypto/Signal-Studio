"""Render the application's vector source to PNG, Windows ICO and macOS ICNS.

Run with the project interpreter. Uses the existing Qt/Pillow dependencies.
"""
from pathlib import Path
import os


def build_icons():
    os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
    from PySide6 import QtCore, QtGui, QtSvg
    from PIL import Image
    app=QtGui.QGuiApplication.instance() or QtGui.QGuiApplication([])
    folder=Path(__file__).resolve().parents[1]/'assets/icons'
    renderer=QtSvg.QSvgRenderer(str(folder/'signalstudio.svg'))
    if not renderer.isValid():raise ValueError('Invalid application icon SVG.')
    image=QtGui.QImage(1024,1024,QtGui.QImage.Format_RGBA8888)
    image.fill(QtCore.Qt.transparent)
    painter=QtGui.QPainter(image);renderer.render(painter);painter.end()
    png=folder/'signalstudio.png'
    if not image.save(str(png)):raise OSError('Cannot save application icon.')
    with Image.open(png) as source:
        source.save(folder/'signalstudio.ico',sizes=[(n,n) for n in (16,20,24,32,40,48,64,128,256)])
        source.save(folder/'signalstudio.icns')
    print('Created PNG (1024 px), multi-resolution ICO and ICNS in assets/icons.')


if __name__=='__main__':build_icons()
