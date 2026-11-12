"""Check settings geometry after styling, tab switches, and scrolling."""
from pathlib import Path
import numpy as np
from PySide6 import QtCore, QtWidgets as Q
from signalstudio.signal_studio import Studio
from signalstudio.studio_workspace import StudioWorkspaceWindow
from signalstudio.analysis_core import SignalData, load_signal
from signalstudio.appearance import AppearanceSettings, current_appearance
from signalstudio.view_controls import ViewControlsDialog


def check():
    app = Q.QApplication.instance() or Q.QApplication([])
    root = Path(__file__).resolve().parents[2]
    out = root / 'teste/rezultate/settings_layout'
    out.mkdir(parents=True, exist_ok=True)
    window = StudioWorkspaceWindow(Studio)
    window.resize(1500, 950)
    window.show()
    studio = window.panels[0].studio
    panel = studio.display_panel
    assert panel.tab_titles == ['Semnal în timp', 'Eye diagram', 'S-parameters']

    def settle():
        for _ in range(12): app.processEvents()

    def check_layout(widget):
        layout = widget.layout()
        if layout is not None:
            children = [layout.itemAt(i).widget() for i in range(layout.count())]
            children = [c for c in children if c is not None and not c.isHidden()]
            for i, child in enumerate(children):
                assert widget.rect().contains(child.geometry()), (type(widget).__name__, child.geometry(), widget.rect())
                if isinstance(child, (Q.QAbstractSpinBox, Q.QComboBox, Q.QPushButton)):
                    assert child.height() + 1 >= child.minimumSizeHint().height(), (type(child).__name__, child.size(), child.minimumSizeHint())
                for other in children[i+1:]:
                    assert not child.geometry().intersects(other.geometry()), (type(widget).__name__, child.geometry(), other.geometry(), child.minimumSize(), child.sizeHint(), child.heightForWidth(child.width()), child.sizePolicy().verticalPolicy())
        for child in widget.findChildren(Q.QWidget, options=QtCore.Qt.FindDirectChildrenOnly):
            if not child.isHidden(): check_layout(child)

    # The same full settings layout must be present before the first import.
    settle()
    assert panel.tabs.isVisible() and panel.channel.isVisible()
    assert panel.channel.placeholderText() and not panel.channel.isEnabled()
    assert window.panels[0].channel.isVisible() and not window.panels[0].channel.isEnabled()
    assert not studio.sparam_group.isEnabled()
    for index, button in enumerate(panel.nav_buttons):
        assert button.isEnabled()
        button.click()
        settle()
        check_layout(panel.tabs.currentWidget())
    panel.tabs.setCurrentIndex(0)
    settle()
    studio.settings_scroll.verticalScrollBar().setValue(0)
    studio.settings_scroll.grab().save(str(out / 'startup_settings.png'))
    studio.add_signal(load_signal(root / 'examples/waveform_data.csv', voltage_column='2'))
    settle()
    assert panel.channel.isEnabled() and window.panels[0].channel.isEnabled()

    for repeat, appearance in enumerate((AppearanceSettings(), AppearanceSettings(theme='white', font_px=16), AppearanceSettings(theme='white', font_px=20))):
        current_appearance().set_values(appearance, persist=False)
        settle()
        for index in range(panel.tabs.count()):
            panel.tabs.setCurrentIndex(index)
            settle()
            page = panel.tabs.currentWidget()
            check_layout(page)
            bar = studio.settings_scroll.verticalScrollBar()
            bar.setValue(bar.maximum())
            settle()
            bottom = page.mapTo(studio.settings_scroll.viewport(), QtCore.QPoint(0, page.height()))
            assert bottom.y() <= studio.settings_scroll.viewport().height(), (index, bottom.y(), studio.settings_scroll.viewport().size(), studio.settings_sidebar.size(), bar.value(), bar.maximum(), page.geometry(), panel.geometry())
            if repeat < 2:
                studio.settings_scroll.grab().save(str(out / f'{appearance.theme}_page_{index}_bottom.png'))
                bar.setValue(0)
                settle()
                studio.settings_sidebar.grab().save(str(out / f'{appearance.theme}_page_{index}_full.png'))
            print(panel.tab_titles[index], page.size(), 'OK')
    # Expand every subgroup: this catches compressed controls hidden by the
    # compact initial presentation, and verifies moving the shared widgets.
    for section in studio.settings_sections.values(): section.set_expanded(True)
    for index in range(panel.tabs.count()):
        panel.tabs.setCurrentIndex(index)
        settle()
        page = panel.tabs.currentWidget()
        check_layout(page)
        assert page.isAncestorOf(studio.line_width)
        assert page.isAncestorOf(studio.channel_color)
        assert page.isAncestorOf(studio.xfont)
        assert page.isAncestorOf(studio.dpi)
        bar = studio.settings_scroll.verticalScrollBar()
        bar.setValue(bar.maximum())
        settle()
        assert page.mapTo(studio.settings_scroll.viewport(), QtCore.QPoint(0, page.height())).y() <= studio.settings_scroll.viewport().height()
        studio.settings_sidebar.grab().save(str(out / f'expanded_page_{index}.png'))
    # Selecting a source or switching waveform/eye mode opens its own domain.
    studio.mode.setCurrentText('Eye diagram')
    settle()
    assert panel.tabs.currentIndex() == 1
    studio.mode.setCurrentText('Semnal in timp')
    settle()
    assert panel.tabs.currentIndex() == 0
    freq = np.linspace(1e6, 5e9, 20)
    source = SignalData(name='S21', path='', kind='sparameter', t=freq,
                        v=np.linspace(-1., -10., 20), w=np.ones(20), note='',
                        sparam_values=np.linspace(.9, .3, 20).astype(complex), sparam_parameter='S21')
    studio.add_signal(source)
    settle()
    assert panel.tabs.currentIndex() == 2
    studio.line_width.setValue(2.5)
    assert studio.selected().line_width == 2.5
    panel.tabs.setCurrentIndex(0)
    settle()
    assert studio.line_width.value() == 2.5
    studio.list.setCurrentRow(0)
    settle()
    assert panel.tabs.currentIndex() == 0
    expanded_height = panel.tabs.currentWidget().height()
    for section in studio.settings_sections.values(): section.set_expanded(False)
    settle()
    assert panel.tabs.currentWidget().height() < expanded_height
    studio.settings_search.setText('font')
    settle()
    font_group = studio.settings_sections['Titlu, fonturi și export']
    assert font_group.isVisible() and font_group.body.isVisible()
    assert panel.tabs.currentWidget().isAncestorOf(studio.xfont)
    check_layout(panel.tabs.currentWidget())
    studio.settings_search.clear()
    settle()
    assert not font_group.body.isVisible()
    for index in range(panel.tabs.count()):
        panel.tabs.setCurrentIndex(index)
        settle()
        check_layout(panel.tabs.currentWidget())
        assert panel.tabs.currentWidget().height() < 1600
    for width in (700, 500):
        window.resizeDocks([window.settings_dock], [width], QtCore.Qt.Horizontal)
        settle()
        for index in range(panel.tabs.count()):
            panel.tabs.setCurrentIndex(index)
            for section in studio.settings_sections.values(): section.set_expanded(True)
            settle()
            check_layout(panel.tabs.currentWidget())
    dialog = ViewControlsDialog(studio)
    dialog.show()
    settle()
    check_layout(panel.tabs.currentWidget())
    dialog.reject()
    settle()
    assert panel.parentWidget() is studio.settings_sidebar
    check_layout(panel.tabs.currentWidget())
    while studio.signals: studio.remove_channel(studio.signals[-1].channel)
    settle()
    assert panel.tabs.isVisible() and panel.channel.isVisible()
    assert panel.channel.count() == 0 and not panel.channel.isEnabled()
    assert not window.panels[0].channel.isEnabled()
    assert all(button.isEnabled() for button in panel.nav_buttons)
    window.close()
    print('SETTINGS LAYOUT OK: all pages, no overlapping rows, bottom reachable.')


if __name__ == '__main__': check()
