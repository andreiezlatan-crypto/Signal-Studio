"""Visual stroke transforms preserve raw populations and exact-cell rendering."""
import unittest
import numpy as np
from matplotlib.figure import Figure
from signalstudio.plot_rendering import density_stroke, draw_eye
from signalstudio.eye_comparison import draw_channel_eye


class DensityWidthTests(unittest.TestCase):
    def setUp(self):
        self.h=np.zeros((21,25));self.h[10,:]=10;self.h[8,5]=2
        self.x=np.linspace(0,2.5e-9,26);self.y=np.linspace(-1,1,22)

    def test_default_and_source_unchanged(self):
        original=self.h.copy()
        self.assertIs(density_stroke(self.h),self.h)
        thin=density_stroke(self.h,.5);wide=density_stroke(self.h,4)
        np.testing.assert_array_equal(self.h,original)
        self.assertLess(thin[8,5],self.h[8,5])
        self.assertGreater(np.count_nonzero(wide),np.count_nonzero(self.h))
        self.assertTrue(np.isfinite(wide).all())

    def test_independent_original_density_and_trace_layers(self):
        for trace in (None,dict(hist=self.h,xe=self.x,ye=self.y)):
            ax=Figure().subplots()
            first,_=draw_eye(ax,self.h,self.x,self.y,width=1.25,trace_display=trace)
            before=first.get_array().copy()
            second,_=draw_eye(ax,self.h,self.x,self.y,width=4,trace_display=trace)
            np.testing.assert_array_equal(first.get_array(),before)
            self.assertFalse(np.ma.allequal(before,second.get_array()))
            self.assertEqual(first.get_extent(),second.get_extent())
            self.assertEqual(first.norm.vmin,second.norm.vmin)
            self.assertEqual(first.norm.vmax,second.norm.vmax)

    def test_exact_cells_bypass_cosmetic_width(self):
        ax=Figure().subplots()
        one,_=draw_eye(ax,self.h,self.x,self.y,style='Celule exacte',width=.3)
        two,_=draw_eye(ax,self.h,self.x,self.y,style='Celule exacte',width=5)
        np.testing.assert_array_equal(one.get_array(),two.get_array())

    def test_monochrome_and_heatmap_preserve_distribution(self):
        for heatmap in (False,True):
            ax=Figure().subplots();grid=dict(hist=self.h,xe=self.x,ye=self.y)
            one,_=draw_channel_eye(ax,grid,color='blue',heatmap=heatmap)
            two,_=draw_channel_eye(ax,grid,color='orange',width=4,heatmap=heatmap)
            self.assertGreater(np.count_nonzero(two.get_array()[...,3]),np.count_nonzero(one.get_array()[...,3]))
            self.assertEqual(one.get_extent(),two.get_extent())


if __name__=='__main__':unittest.main()
