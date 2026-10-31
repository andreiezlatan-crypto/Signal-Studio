import unittest
import numpy as np
from matplotlib.figure import Figure
from signalstudio.plot_rendering import draw_eye

class TranslationTests(unittest.TestCase):
 def grid(self):
  return np.array([[1.,2.,3.],[4.,5.,6.]]),np.array([-2.,-1.,0.,1.])*1e-9,np.array([-.2,0.,.2])
 def test_original_cells_shift_without_changing_population(self):
  h,x,y=self.grid();copy=h.copy();ax=Figure().subplots()
  for style in ('Fluent','Celule exacte'):
   a,_=draw_eye(ax,h,x,y,style=style,xscale=1e-9,view_time_shift=2e-9)
   if style=='Celule exacte':np.testing.assert_allclose(a.get_coordinates()[0,:,0],(0,1,2,3),atol=1e-12)
   else:np.testing.assert_allclose(a.get_extent()[:2],(0,3),atol=1e-12)
   np.testing.assert_array_equal(a.get_array(),h)
  np.testing.assert_array_equal(h,copy)
 def test_fine_trace_has_source_and_view_offsets_once(self):
  h,x,y=self.grid();ax=Figure().subplots()
  a,_=draw_eye(ax,h,x,y,style='Trase fine',xscale=1e-9,trace_display=dict(hist=h,xe=x,ye=y),time_offset=.25e-9,view_time_shift=2e-9)
  np.testing.assert_allclose(a.get_extent()[:2],(.25,3.25),atol=1e-12)
 def test_publication_grid_offsets_and_native_edges_preserved(self):
  h,x,y=self.grid();ax=Figure().subplots();g=dict(hist=h,xe=x,ye=y,publication_quality=True)
  a,_=draw_eye(ax,h,x,y,xscale=1e-9,display_grid=g,time_offset=.25e-9,view_time_shift=2e-9)
  np.testing.assert_allclose(a.get_extent()[:2],(.25,3.25),atol=1e-12)
  np.testing.assert_array_equal(g['xe'],x)

if __name__=='__main__':unittest.main()
