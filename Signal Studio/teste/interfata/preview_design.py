"""Render all application workspaces with the shared design system."""
from pathlib import Path
from PySide6 import QtCore, QtWidgets as Q
from signalstudio.signal_studio import Studio
from signalstudio.studio_workspace import StudioWorkspaceWindow
from signalstudio.analysis_core import load_signal
from signalstudio.appearance import AppearanceSettings, current_appearance


def main():
    app = Q.QApplication.instance() or Q.QApplication([])
    root = Path(__file__).resolve().parents[2]
    out = root / 'teste/rezultate/design'
    out.mkdir(parents=True, exist_ok=True)
    window = StudioWorkspaceWindow(Studio)
    window.resize(1680, 1050)
    window.show()
    manager = current_appearance()
    previous = manager.values

    def settle():
        for _ in range(16): app.processEvents()

    try:
        manager.set_values(AppearanceSettings(theme='white', font_px=13), persist=False)
        settle()
        window.grab().save(str(out / 'startup.png'))
        studio = window.panels[0].studio
        studio.add_signal(load_signal(root / 'examples/waveform_data.csv', voltage_column='2', name='Waveform · măsurat'))
        for theme in ('white', 'blue', 'black'):
            manager.set_values(AppearanceSettings(theme=theme, font_px=13), persist=False)
            for tab in range(window.tabs.count()):
                window.tabs.setCurrentIndex(tab)
                settle()
                if tab == 0:
                    studio.render_timer.stop(); studio.render(); studio.canvas.draw()
                window.grab().save(str(out / f'{theme}_workspace_{tab}.png'))
        window.tabs.setCurrentIndex(0)
        manager.set_values(AppearanceSettings(theme='white', font_px=16), persist=False)
        settle()
        window.grab().save(str(out / 'large_font.png'))
        print('DESIGN PREVIEWS OK: startup, all four workspaces, three themes, large font.')
    finally:
        manager.set_values(previous, persist=False)
        window.close()
        app.sendPostedEvents(None, QtCore.QEvent.DeferredDelete)


if __name__ == '__main__': main()
