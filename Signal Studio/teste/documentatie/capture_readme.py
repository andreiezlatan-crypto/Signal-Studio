"""Capture the real workspace with generated data, without loading user files.

Run from the application directory:
QT_QPA_PLATFORM=offscreen .venv/bin/python -m teste.documentatie.capture_readme

Inspect teste/rezultate/documentatie/workspace.png before copying the approved
image to assets/screenshots/workspace.png for the repository README.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import time

import numpy as np
from scipy.ndimage import gaussian_filter1d
from PySide6 import QtCore, QtWidgets as Q

from signalstudio.analysis_core import SignalData, unit_weights
from signalstudio.appearance import AppearanceSettings, install_appearance
from signalstudio.localization import install_localization
from signalstudio.signal_studio import Studio
from signalstudio.studio_workspace import StudioWorkspaceWindow


def capture():
    app = Q.QApplication.instance() or Q.QApplication([])
    install_localization().set_language('en', persist=False)
    install_appearance().set_values(AppearanceSettings(), persist=False)
    rng = np.random.default_rng(471)
    ui = 125e-12
    samples_per_bit = 64
    bits = rng.integers(0, 2, 360)
    # Place transitions at mid-UI so both crossing directions are visible.
    voltage = np.roll(gaussian_filter1d(np.repeat(bits * .45 - .225, samples_per_bit), 4.), samples_per_bit // 2)
    voltage += rng.normal(0, .003, voltage.size)
    t = np.arange(voltage.size) * ui / samples_per_bit
    output = Path(__file__).resolve().parents[2] / 'teste/rezultate/documentatie/workspace.png'
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as temporary:
        window = StudioWorkspaceWindow(Studio, tools_directory=Path(temporary) / 'recovery')
        errors = []
        for panel in window.panels:
            panel.studio.error = lambda error: errors.append(str(error))
        try:
            window.resize(2200, 1250)
            window.show()
            app.processEvents()
            window.panels[0].studio.add_signal(SignalData(
                'NRZ demonstration', '', 'waveform', t, voltage,
                unit_weights(t.size), color='#45cbd8'))
            window.layout_choice.setCurrentText('2 coloane')
            window.tables_action.setChecked(False)
            for index, panel in enumerate(window.panels[:2]):
                studio = panel.studio
                studio.ui.setValue(125)
                studio.xunit.setCurrentText('ns' if index == 0 else 'ps')
                studio.yunit.setCurrentText('mV')
                studio.title.setText('Time domain' if index == 0 else 'Eye diagram')
                studio.xlabel.setText('Time')
                studio.ylabel.setText('Voltage')
                studio.mode.setCurrentText('Semnal in timp' if index == 0 else 'Eye diagram')
                studio.render_style.setCurrentText('Celule exacte' if index == 0 else 'Densitate continua')
                studio.xfont.setValue(12)
                studio.yfont.setValue(12)
                studio.title_font.setValue(14)
                studio.legend_font.setValue(9)
                studio.render_timer.stop()
                studio.render()
                if index == 0:
                    studio.ax.set_xlim(0, 1.5)
                    studio.ax.set_ylim(-300, 300)
                studio.canvas.draw()
                assert 'status' not in studio.metrics, studio.metrics
            window.activate(window.panels[0])
            window.resizeDocks([window.settings_dock], [500], QtCore.Qt.Horizontal)
            deadline = time.monotonic() + 2
            while time.monotonic() < deadline:
                app.processEvents()
                time.sleep(.02)
            # Flush deferred renders before capturing the actual Qt interface.
            for index, panel in enumerate(window.panels[:2]):
                studio = panel.studio
                studio.render_timer.stop()
                studio.render()
                if index == 0:
                    studio.ax.set_xlim(0, 1.5)
                    studio.ax.set_ylim(-300, 300)
                studio.canvas.draw()
            app.processEvents()
            assert not errors, errors
            assert window.grab().save(str(output))
            print(output)
        finally:
            window.close()
            app.processEvents()


if __name__ == '__main__':
    capture()
