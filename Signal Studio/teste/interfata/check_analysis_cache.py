"""Display-only redraws reuse full-source waveform analysis; inputs invalidate it."""
from pathlib import Path
from unittest.mock import patch
from PySide6 import QtWidgets as Q
from signalstudio.analysis_core import load_signal
from signalstudio.signal_studio import Studio
from signalstudio.signal_characteristics import waveform_characteristics


def check():
    app=Q.QApplication.instance() or Q.QApplication([]);s=Studio()
    try:
        data=load_signal(Path(__file__).resolve().parents[2]/'examples/waveform_data.csv',voltage_column='2')
        with patch('signalstudio.signal_studio.waveform_characteristics',wraps=waveform_characteristics) as analyze:
            s.add_signal(data);s.render_timer.stop();s.render();first=s.metrics.copy();assert analyze.call_count==1
            s.xfont.setValue(s.xfont.value()+1);s.render_timer.stop();s.render()
            s.center.setValue(.2);s.tdiv.setValue(.03);s.render_timer.stop();s.render()
            assert analyze.call_count==1 and s.metrics==first
            s.vref.setValue(s.vref.value()+.01);s.render_timer.stop();s.render();assert analyze.call_count==2
            s.offset.setValue(2.);s.render_timer.stop();s.render();assert analyze.call_count==3
            s.remove_channel(data.channel);s.render_timer.stop();s.render();assert s._waveform_analysis is None and s.last_points is None
        print('ANALYSIS CACHE OK: full-source metrics unchanged by fonts/zoom; threshold/offset invalidate; deletion releases state.')
    finally:s.close();app.processEvents()

if __name__=='__main__':check()
