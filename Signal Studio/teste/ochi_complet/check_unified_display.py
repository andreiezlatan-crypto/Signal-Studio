"""One actual display panel, short-persistence preset, navigation and dialog lifecycle."""
from pathlib import Path
from copy import deepcopy
import json
import numpy as np
from PySide6 import QtCore, QtWidgets as Q
from signalstudio.signal_studio import Studio, safe_json
from signalstudio.view_controls import ViewControlsDialog
from teste.interfata.check_workspace import wait_for


def redraw(s):
    s.render_timer.stop(); s.render(); assert 'status' not in s.metrics, s.metrics; s.canvas.draw()


def main():
    app = Q.QApplication.instance() or Q.QApplication([])
    s = Studio(); restored = Studio(); dialog = None
    out = Path('teste/rezultate/ochi_complet'); out.mkdir(parents=True, exist_ok=True)
    try:
        payload = json.loads((out/'RX_ochi_complet_256ns.json').read_text())
        s.load_session_payload(payload); wait_for(app, lambda: not s.loading and len(s.signals) == 2, timeout=60)
        redraw(s); metrics = deepcopy(s.metrics); original = s.selected().v.copy()
        clock, pll, ui = s.reference(), s.clock_pll_config(), s.ui.value()
        s.channel_transition_view.setCurrentText('Doar 1→0')
        s.clear_eye_64.click(); redraw(s)
        assert s.selected().eye_persistence_ns == 64 and s.selected().eye_persistence_position == 50
        assert s.selected().eye_transition_view == 'Toate tranzitiile'
        assert safe_json(metrics) == safe_json(s.metrics)
        np.testing.assert_array_equal(original, s.selected().v)
        assert s.reference() is clock and s.clock_pll_config() == pll and s.ui.value() == ui
        assert list(s.settings_sections) == ['Vizualizare', 'Sincronizare', 'Masca']
        assert len(s.settings_widget.findChildren(Q.QScrollArea)) == 1
        for name in ('line_width', 'channel_tone', 'auto_view', 'binx', 'cmap', 'xfont', 'marker_mode', 'sample_points'):
            assert s.display_panel.isAncestorOf(getattr(s, name)), name
        s.settings_search.setText('font'); assert s.display_panel.tabs.currentIndex() == 3
        assert not s.settings_sections['Sincronizare'].isVisible()
        s.settings_search.clear()
        for iteration in range(3):
            dialog = ViewControlsDialog(s); dialog.show(); app.processEvents()
            assert dialog.controls['line_width'] is s.line_width
            assert len(dialog.findChildren(Q.QScrollArea)) == 1
            assert sum(dialog.tabs.widget(i).isVisible() for i in range(dialog.tabs.count())) == 1
            dialog.search.setText('persistenta'); assert dialog.tabs.currentIndex() == 0
            dialog.controls['channel_persistence_position'].setValue(50)
            if iteration == 0:
                dialog.grab().save(str(out/'Vizualizare_unificata_64ns.png'))
                dialog.reject()
            elif iteration == 1:
                dialog.close()
            else:
                dialog.accept()
            assert s.display_panel.parentWidget() is s.display_section.body
            dialog.deleteLater(); app.sendPostedEvents(None, QtCore.QEvent.DeferredDelete); dialog = None
            assert s.line_width.value() == 1.25
        target = out/'RX_ochi_complet_64ns.json'
        s.write_json(target, s.session_payload())
        s.figure.savefig(out/'RX_ochi_complet_64ns_program.png', dpi=160)
        restored.load_session_payload(json.loads(target.read_text()))
        wait_for(app, lambda: not restored.loading and len(restored.signals) == 2, timeout=60)
        redraw(restored); assert restored.selected().eye_persistence_ns == 64
        s.full_capture.click(); redraw(s)
        assert not any(x.get_gid() == 'display_persistence_scope' for x in s.ax.texts)
        assert safe_json(metrics) == safe_json(s.metrics)
        print('Unified display OK: real RX 64 ns, both transitions, original metrics/clock/PLL/UI, single source controls and scroll, search, repeated dialog lifecycle, session and export.')
    finally:
        if dialog: dialog.close()
        s.close(); restored.close()


if __name__ == '__main__': main()
