import unittest
import numpy as np
from signalstudio.eye_clarity import clarity_grid, presentation_grid, boundary_note, MAX_PIXELS
from signalstudio.analysis_core import SignalData

class ClarityTests(unittest.TestCase):
    def grid(self):
        h=np.zeros((80,100),dtype=np.float32);h[38:42,:]=20;h[10,20]=1
        return dict(hist=h,xe=np.linspace(-1,1,101),ye=np.linspace(-2,2,81))
    def test_coordinates_and_native_unchanged(self):
        g=self.grid();before=g['hist'].copy();out=clarity_grid(g,70,3)
        np.testing.assert_array_equal(g['hist'],before)
        self.assertEqual(out['hist'].shape,(240,300))
        for axis in ('xe','ye'):np.testing.assert_equal(out[axis][[0,-1]],g[axis][[0,-1]])
        self.assertTrue(np.all(out['hist']>=0));self.assertLessEqual(out['hist'].max(),20)
    def test_weak_speckle_suppressed(self):
        out=clarity_grid(self.grid(),70,1)['hist']
        self.assertLess(out[10,20],.5)
        self.assertGreater(out[39,20],10)
    def test_budget_and_source_bounds(self):
        g=self.grid();g['hist']=np.ones((1024,512),dtype=np.float32)
        g['xe']=np.linspace(-1,1,513);g['ye']=np.linspace(-2,2,1025)
        out=clarity_grid(g,50,3)
        self.assertLessEqual(out['hist'].size,MAX_PIXELS)
        self.assertIn('inferioara',boundary_note(g))
        self.assertIn('superioara',boundary_note(g))
    def test_cache_and_bypass(self):
        s=SignalData('test','','eye',np.arange(2),np.arange(2),np.ones(2));g=self.grid()
        self.assertIs(presentation_grid(s,g),g)
        s.eye_cleanup=True;a=presentation_grid(s,g)
        self.assertIs(presentation_grid(s,g),a)
        s.eye_cleanup_strength=90;self.assertIsNot(presentation_grid(s,g),a)
        s.eye_cleanup=False;self.assertIs(presentation_grid(s,g),g)
    def test_contour_removes_stripes_and_sparse_background(self):
        h=np.zeros((1024,128),dtype=np.float32)
        h[450:550]=20+12*(-1.)**np.arange(100)[:,None]
        h[200,60]=1
        g=dict(hist=h,xe=np.linspace(0,1,129),ye=np.linspace(-1,1,1025))
        out=clarity_grid(g,85,1,mode='Contur curat',background=25)['hist']
        self.assertLess(out[470:530,60].std(),h[470:530,60].std()*.05)
        self.assertEqual(out[200,60],0)
        self.assertGreater(out[500,60],10)
        np.testing.assert_array_equal(g['hist'],h)
    def test_contour_zero_settings_preserve_population(self):
        g=self.grid()
        np.testing.assert_array_equal(clarity_grid(g,0,1,'Contur curat',0)['hist'],g['hist'])
    def test_renderer_transparency_and_palette(self):
        from matplotlib.figure import Figure
        from matplotlib.colors import LinearSegmentedColormap
        from signalstudio.plot_rendering import draw_eye
        from signalstudio.eye_comparison import draw_channel_eye
        g=self.grid();clean=clarity_grid(g,85,2,'Contur curat',25)
        f=Figure();ax=f.subplots()
        palette=LinearSegmentedColormap.from_list('custom',['black','orange','white'])
        image,info=draw_eye(ax,g['hist'],g['xe'],g['ye'],display_grid=clean,cmap=palette,width=.6)
        self.assertEqual(image.get_array().shape,(160,200,4))
        self.assertEqual(info['colorbar_label'],'Intensitate relativa (vizuala)')
        self.assertEqual(image.get_array()[10,10,3],0)
        self.assertGreater(image.get_array()[80,100,3],.5)
        f.colorbar(image,ax=ax)
        other,_=draw_channel_eye(ax,clean,color='red',heatmap=True,width=.6,opacity=.3)
        self.assertLessEqual(other.get_array()[...,3].max(),.3)
        exact,_=draw_eye(ax,g['hist'],g['xe'],g['ye'],display_grid=clean,style='Celule exacte')
        self.assertEqual(exact.get_array().shape,g['hist'].shape)
    def test_invalid(self):
        for strength,scale in ((-1,2),(101,2),(np.nan,2),(50,5)):
            with self.assertRaises(ValueError):clarity_grid(self.grid(),strength,scale)

if __name__=='__main__':unittest.main()
