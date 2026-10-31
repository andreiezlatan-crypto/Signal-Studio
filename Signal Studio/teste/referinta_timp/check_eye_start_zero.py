"""Translate an entire eye view, overlays and markers; never crop or alter data."""
from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
from dataclasses import replace
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.analysis_core import load_signal
from signalstudio.signal_studio import Studio,safe_json
from signalstudio.export_settings import ExportSettings,export_figure
from teste.interfata.check_workspace import wait_for


def redraw(s):
 s.render_timer.stop();s.render();assert 'status' not in s.metrics,s.metrics
 s.canvas.draw()


def check():
 app=Q.QApplication.instance() or Q.QApplication([]);s=Studio();loaded=Studio()
 try:
  with TemporaryDirectory(prefix='Signal Studio time reference ') as d:
   p=Path(d)/'eye.csv'
   x=np.linspace(-1.96875,1.96875,64);v=np.linspace(-.3,.3,48)
   h=1+15*np.exp(-((v[:,None]-.15*np.cos(x[None,:]*np.pi))/.04)**2)
   p.write_text('Time [ns],Voltage [V],Population\n'+''.join(f'{t:.10g},{y:.10g},{w:.10g}\n' for y,row in zip(v,h) for t,w in zip(x,row)))
   data=load_signal(p,kind='eye');other=replace(data,name='Other',offset=.25e-9)
   s.add_signal(data);s.add_signal(other);s.list.setCurrentRow(0)
   s.mode.setCurrentText('Eye diagram');s.xunit.setCurrentText('ns')
   s.eye_colors.setCurrentText('Densitati originale');s.eye_overlay.setChecked(True)
   s.markers=[dict(name='M1',t=-1e-9,v=.1)]
   raw=(data.t.copy(),data.v.copy(),data.w.copy(),data.offset,other.offset)
   for style in ('Fluent','Celule exacte','Trase fine'):
    s.render_style.setCurrentText(style);s.set_eye_time_shift(0.);redraw(s)
    s.ax.set_xlim(-2,2);s.ax.set_ylim(-.35,.35);redraw(s)
    before=deepcopy(s.metrics)
    old_extents=[image.get_extent() for image in s.ax.images]
    s.shift_eye_start_to_zero();redraw(s)
    np.testing.assert_allclose(s.ax.get_xlim(),(0,4),atol=1e-10)
    np.testing.assert_allclose(s.ax.get_ylim(),(-.35,.35))
    assert safe_json(before)==safe_json(s.metrics)
    np.testing.assert_allclose(s.marker_artists[-1].xy,(1,.1))
    for old,image in zip(old_extents,s.ax.images):np.testing.assert_allclose(image.get_extent()[:2],np.array(old[:2])+2,atol=1e-10)
    assert s.eye_time_shift_s==2e-9
    s.shift_eye_start_to_zero();redraw(s);assert abs(s.eye_time_shift_s-2e-9)<1e-20
    if style=='Celule exacte':
     coords=s.ax.collections[0].get_coordinates()[...,0]
     assert coords.min()>-1e-9 and coords.max()>3.9
   s.eye_zero_time.setChecked(True);s.channel_publication.setChecked(True);s.channel_cleanup.setChecked(True)
   s.channel_cleanup_mode.setCurrentText('Contur curat');redraw(s)
   s.set_eye_time_shift(0.);redraw(s);s.ax.set_xlim(-2,2)
   s.shift_eye_start_to_zero();redraw(s)
   np.testing.assert_allclose(s.ax.get_xlim(),(0,4),atol=1e-10)
   for fmt in ('png','pdf'):
    export_figure(s.figure,Path(d)/('eye.'+fmt),ExportSettings(width=1200,height=700,dpi=200,format=fmt),report=s.export_report_context())
    np.testing.assert_allclose(s.ax.get_xlim(),(0,4),atol=1e-10)
   assert s.export_report_context()['display_shift'][0]==s.eye_display_shift()[0]
   s.xunit.setCurrentText('ps');redraw(s)
   np.testing.assert_allclose(s.ax.get_xlim(),(0,4000),atol=1e-7)
   loaded.load_session_payload(s.session_payload());wait_for(app,lambda:not loaded.loading and len(loaded.signals)==2)
   redraw(loaded);assert loaded.eye_time_shift_s==s.eye_time_shift_s
   np.testing.assert_allclose(loaded.ax.get_xlim(),(0,4000),atol=1e-7)
   loaded.cmap.setCurrentText('viridis');redraw(loaded)
   np.testing.assert_allclose(loaded.ax.get_xlim(),(0,4000),atol=1e-7)
   s.set_eye_time_shift(0.);redraw(s)
   np.testing.assert_allclose(s.ax.get_xlim(),(-2000,2000),atol=1e-7)
   for old,now in zip(raw[:3],(data.t,data.v,data.w)):np.testing.assert_array_equal(old,now)
   assert (data.offset,other.offset)==raw[3:]
   s.auto_view.setChecked(True);redraw(s);before=np.diff(s.ax.get_xlim())[0]
   s.shift_eye_start_to_zero();redraw(s)
   assert s.auto_view.isChecked()
   np.testing.assert_allclose(s.ax.get_xlim()[0],0,atol=1e-7)
   np.testing.assert_allclose(np.diff(s.ax.get_xlim())[0],before)
   loaded_before=loaded.eye_time_shift_s
   s.set_eye_time_shift(s.eye_time_shift_s+1e-9);assert loaded.eye_time_shift_s==loaded_before
   s.mode.setCurrentText('Semnal in timp');assert s.eye_display_shift()==(0.,0.)
  print('EYE START ZERO OK: -2..2 -> 0..4, no clipping/data changes, overlays/markers, exact/fine/publication, units, auto/manual, PNG/PDF, sessions, undo and independent views.')
 finally:s.close();loaded.close();app.processEvents()

if __name__=='__main__':check()
