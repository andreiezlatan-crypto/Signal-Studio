"""Inactive plots defer work; explicit snapshots stay coherent and release caches."""
from pathlib import Path
import time
from PySide6 import QtWidgets as Q
from signalstudio.analysis_core import load_signal
from signalstudio.signal_studio import Studio
from signalstudio.studio_workspace import StudioWorkspaceWindow


def settle(app):
    end=time.monotonic()+.35
    while time.monotonic()<end:app.processEvents();time.sleep(.01)


def check():
    app=Q.QApplication.instance() or Q.QApplication([]);w=StudioWorkspaceWindow(Studio)
    try:
        w.show();counts={1:0,2:0,3:0}
        for p in w.panels:
            p.studio.metrics_changed.connect(lambda metrics,n=p.number:counts.__setitem__(n,counts[n]+1))
        data=load_signal(Path(__file__).resolve().parents[2]/'examples/eye_grid.csv',kind='eye')
        w.panel(1).studio.add_signal(data);settle(app)
        assert counts[1]>0 and counts[2]==counts[3]==0,counts
        assert all(w.panel(n).studio.render_suspended and not w.panel(n).studio.render_timer.isActive() for n in [2,3])
        w.layout_choice.setCurrentText('3 coloane');settle(app)
        assert counts[2]>0 and counts[3]>0
        w.layout_choice.setCurrentText('1 grafic');settle(app)
        assert all(w.panel(n).studio.cached_eye is None and w.panel(n).studio.last_points is None for n in [2,3])
        before=counts.copy();w.tabs.setCurrentIndex(1)
        w.panel(1).studio.schedule();settle(app);assert counts==before
        w.tabs.setCurrentIndex(0);settle(app);assert counts[1]>before[1]
        payload=w.session_payload()
        assert len(payload['workspace']['panels'])==3
        for record in payload['workspace']['panels']:
            assert record['session']['metrics']['point_count']==data.t.size
        assert all(w.panel(n).studio.cached_eye is None for n in [2,3])
        print('SUSPENSION OK: hidden plots/tabs idle; reopening renders; explicit session snapshots are complete and release hidden caches.')
    finally:w.close();app.processEvents()

if __name__=='__main__':check()
