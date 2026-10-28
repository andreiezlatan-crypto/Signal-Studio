"""Per-channel stroke width: waveform/eye overlays, metrics, sessions and legacy."""
from copy import deepcopy
from pathlib import Path
from dataclasses import replace
from tempfile import TemporaryDirectory
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.analysis_core import load_signal
from signalstudio.signal_studio import Studio, safe_json
from signalstudio.export_settings import ExportSettings, export_figure
from .check_eye_comparison import generated
from .check_workspace import wait_for


def redraw(s):
    s.render_timer.stop();s.render()
    assert 'status' not in s.metrics,s.metrics


def check():
    app=Q.QApplication.instance() or Q.QApplication([])
    windows=[]
    def studio():
        s=Studio();windows.append(s);return s
    try:
        s=studio();root=Path(__file__).resolve().parents[2]
        first=load_signal(root/'examples/waveform_data.csv',voltage_column='2')
        second=replace(first,name='Second',channel=0,color='')
        s.add_signal(first);s.add_signal(second);s.list.setCurrentRow(0)
        s.line_width.setValue(.6);s.list.setCurrentRow(1);assert s.line_width.value()==1.25
        s.line_width.setValue(3.5);redraw(s)
        widths={line.get_label():line.get_linewidth() for line in s.ax.lines}
        assert widths[s.channel_label(first)]==.6 and widths[s.channel_label(second)]==3.5,widths
        s.list.setCurrentRow(0);assert s.line_width.value()==.6
        s.line_width.setValue(.9);assert second.line_width==3.5;redraw(s)
        with TemporaryDirectory(prefix='Signal Studio channel width ') as folder:
            export_figure(s.figure,Path(folder)/'waveforms.png',ExportSettings(width=1000,height=650,dpi=100))
        assert {line.get_label():line.get_linewidth() for line in s.ax.lines if line.get_label() in (s.channel_label(first),s.channel_label(second))}=={s.channel_label(first):.9,s.channel_label(second):3.5}
        payload=safe_json(s.session_payload())
        assert [source['line_width'] for source in payload['sources']]==[.9,3.5]
        restored=studio();restored.load_session_payload(payload)
        wait_for(app,lambda:restored.loading==0 and restored.pending_session is None)
        assert [source.line_width for source in restored.signals]==[.9,3.5]
        assert restored.line_width.value()==.9
        # Before this feature a single global width applied to every source.
        legacy=deepcopy(payload);legacy['display_rendering']['waveform_width']=2.75
        for source in legacy['sources']:source.pop('line_width')
        older=studio();older.load_session_payload(legacy)
        wait_for(app,lambda:older.loading==0 and older.pending_session is None)
        assert [source.line_width for source in older.signals]==[2.75,2.75]
        eye=studio();a=generated('CH one');b=generated('CH two',.04)
        eye.add_signal(a);eye.add_signal(b);eye.ui.setValue(2500);eye.prepare_eye_comparison()
        redraw(eye);eye.list.setCurrentRow(0);redraw(eye)
        baseline=[image.get_array().copy() for image in eye.ax.images];metrics=eye.metrics.copy()
        raw=[a.w.copy(),b.w.copy()];bounds=(eye.ax.get_xlim(),eye.ax.get_ylim())
        eye.line_width.setValue(3.5);redraw(eye)
        # Selected image comes first, then the second visible channel.
        assert not np.array_equal(baseline[0],eye.ax.images[0].get_array())
        np.testing.assert_array_equal(baseline[1],eye.ax.images[1].get_array())
        assert b.line_width==1.25 and eye.metrics==metrics
        assert bounds==(eye.ax.get_xlim(),eye.ax.get_ylim())
        np.testing.assert_array_equal(a.w,raw[0]);np.testing.assert_array_equal(b.w,raw[1])
        eye.list.setCurrentRow(1);assert eye.line_width.value()==1.25
        eye.line_width.setValue(.5);assert a.line_width==3.5;redraw(eye)
        layers=[image.get_array().copy() for image in eye.ax.images]
        with TemporaryDirectory(prefix='Signal Studio eye width ') as folder:
            export_figure(eye.figure,Path(folder)/'eye.png',ExportSettings(width=1000,height=650,dpi=100))
        for expected,image in zip(layers,eye.ax.images):np.testing.assert_array_equal(expected,image.get_array())
        print('CHANNEL WIDTHS OK: independent waveform and eye layers, stable metrics/axes, selection, saved sessions and legacy migration.')
    finally:
        for s in windows:s.close()
        app.processEvents()


if __name__=='__main__':check()
