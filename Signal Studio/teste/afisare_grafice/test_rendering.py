"""Verify that cosmetic rendering cannot alter numerical validation."""
import unittest
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from signalstudio.plot_rendering import draw_eye, draw_waveform, STYLES
from signalstudio.analysis_core import eye_metrics

class RenderingTests(unittest.TestCase):
    def test_all_styles_preserve_input_and_metrics(self):
        h=np.zeros((8,12));h[1,:]=10;h[6,:]=10;h[:,1]=2;h[:,-2]=2
        original=h.copy()
        xe=np.linspace(0,1e-9,13);ye=np.linspace(-.5,.5,9)
        expected=eye_metrics(h,xe,ye,.5e-9,0)
        for style in STYLES:
            with self.subTest(style=style):
                figure=Figure();FigureCanvasAgg(figure)
                ax=figure.add_subplot()
                image,info=draw_eye(ax,h,xe,ye,style=style)
                figure.canvas.draw()
                np.testing.assert_array_equal(h,original)
                self.assertEqual(eye_metrics(h,xe,ye,.5e-9,0),expected)
                self.assertEqual(info["cosmetic_smoothing"],style=="Persistenta luminoasa")
                self.assertIsNotNone(image)

    def test_exact_cells_use_full_population_scale(self):
        h=np.ones((8,12));h[0,0]=1000
        figure=Figure();ax=figure.add_subplot()
        image,info=draw_eye(ax,h,np.arange(13.),np.arange(9.),style="Celule exacte",contrast=90)
        self.assertEqual(image.norm.vmax,1000)
        self.assertFalse(info["clipped"])

    def test_fluent_interpolates_only_mapped_colors(self):
        h=np.ones((8,12))
        figure=Figure();ax=figure.add_subplot()
        image,_=draw_eye(ax,h,np.arange(13.),np.arange(9.),style="Fluent")
        self.assertEqual(image.get_interpolation_stage(),"rgba")
        self.assertEqual(image.get_interpolation(),"bilinear")

    def test_glow_does_not_interpolate_or_shift_waveform_samples(self):
        x=np.array([0.,1.,2.]);y=np.array([-1.,2.,-1.])
        figure=Figure();ax=figure.add_subplot()
        lines=draw_waveform(ax,x,y,color="cyan",label="test",glow=True)
        np.testing.assert_array_equal(lines[0].get_xdata(),x)
        np.testing.assert_array_equal(lines[0].get_ydata(),y)

    def test_uniform_population_remains_visible(self):
        h=np.ones((8,12))
        figure=Figure();ax=figure.add_subplot()
        image,_=draw_eye(ax,h,np.arange(13.),np.arange(9.),style="Fluent")
        self.assertGreater(float(image.norm(1.)),.9)

    def test_waveform_opacity_and_dash_are_per_signal(self):
        figure=Figure();ax=figure.add_subplot()
        first=draw_waveform(ax,[0,1],[0,1],color="cyan",label="CH1",opacity=.25,line_style="--")[0]
        second=draw_waveform(ax,[0,1],[1,0],color="orange",label="CH2",opacity=.9,line_style="-")[0]
        self.assertEqual(first.get_alpha(),.25)
        self.assertEqual(second.get_alpha(),.9)
        self.assertEqual(first.get_linestyle(),"--")
        self.assertNotEqual(first.get_color(),second.get_color())
