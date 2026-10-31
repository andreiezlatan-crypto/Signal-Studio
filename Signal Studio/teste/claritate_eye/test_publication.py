"""Publication interpolation preserves SI coordinates, limits and source grids."""
import unittest
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from signalstudio.eye_publication import sample_view, PublicationEyeImage
from signalstudio.eye_clarity import presentation_grid
from signalstudio.analysis_core import SignalData
from signalstudio.plot_rendering import density_stroke,draw_eye

class PublicationTests(unittest.TestCase):
    def test_pixel_centres_identity(self):
        h=np.arange(80,dtype=np.float32).reshape(8,10)
        out,extent=sample_view(h,(0,10,0,8),(0,10,0,8),(10,8))
        np.testing.assert_allclose(out,h,atol=1e-5)
        self.assertEqual(extent,(0,10,0,8))
    def test_visible_region_and_budget(self):
        h=np.ones((100,100),dtype=np.float32)
        out,extent=sample_view(h,(-5,5,-1,1),(0,2,-.5,.5),(6000,4000),max_pixels=100000)
        self.assertLessEqual(out.size,100000)
        self.assertEqual(extent,(0,2,-.5,.5));np.testing.assert_allclose(out,1)
        self.assertIsNone(sample_view(h,(-5,5,-1,1),(6,7,-1,1),(100,100)))
        strip,_=sample_view(h,(-5,5,-1,1),(0,2,-.5,.5),(1_000_000,2),max_pixels=100000)
        self.assertLessEqual(strip.size,100000)
    def test_interpolation_stays_in_native_range(self):
        h=np.zeros((20,20),dtype=np.float32);h[7:10,8:12]=9
        before=h.copy();out,_=sample_view(h,(0,1,0,1),(.3,.8,.2,.7),(400,300))
        self.assertTrue(np.isfinite(out).all());self.assertGreaterEqual(out.min(),0)
        self.assertLessEqual(out.max(),9);np.testing.assert_array_equal(h,before)
    def test_publication_cache_bypasses_full_grid_upscale(self):
        h=np.ones((64,80),dtype=np.float32);g=dict(hist=h,xe=np.arange(81),ye=np.arange(65))
        s=SignalData('test','','eye',np.arange(2),np.arange(2),np.ones(2),eye_cleanup=True,eye_resolution=3)
        normal=presentation_grid(s,g);self.assertEqual(normal['hist'].shape,(192,240))
        s.eye_publication_quality=True;article=presentation_grid(s,g)
        self.assertEqual(article['hist'].shape,h.shape);self.assertTrue(article['publication_quality'])
        self.assertIs(presentation_grid(s,g),article)
        s.eye_cleanup=False;self.assertIs(presentation_grid(s,g)['hist'],h)
    def test_fixed_stroke_reference_independent_of_view(self):
        h=np.arange(1,101,dtype=float).reshape(10,10)
        full=density_stroke(h,.6,reference_peak=100)
        crop=density_stroke(h[3:7,3:7],.6,reference_peak=100)
        np.testing.assert_allclose(full[3:7,3:7],crop)
    def test_zoom_export_and_exact_bypass(self):
        from io import BytesIO
        h=np.zeros((60,50),dtype=np.float32);h[20:40]=5
        g=dict(hist=h,xe=np.linspace(0,1,51),ye=np.linspace(-1,1,61),publication_quality=True)
        fig=Figure(figsize=(5,3));FigureCanvasAgg(fig);ax=fig.subplots()
        image,_=draw_eye(ax,h,g['xe'],g['ye'],display_grid=g,width=.6)
        self.assertIsInstance(image,PublicationEyeImage)
        self.assertEqual(image.get_zorder(),0)
        ax.set_xlim(.2,.6);ax.set_ylim(-.6,.6);limits=(ax.get_xlim(),ax.get_ylim())
        fig.colorbar(image,ax=ax);fig.canvas.draw()
        for format in ('png','pdf'):
            b=BytesIO();fig.savefig(b,format=format,dpi=200,bbox_inches='tight');self.assertGreater(b.tell(),500)
        np.testing.assert_array_equal(ax.get_xlim(),limits[0]);np.testing.assert_array_equal(ax.get_ylim(),limits[1])
        self.assertEqual(len(ax.images),1)
        exact,_=draw_eye(ax,h,g['xe'],g['ye'],display_grid=g,style='Celule exacte')
        self.assertNotIsInstance(exact,PublicationEyeImage)

if __name__=='__main__':unittest.main()
