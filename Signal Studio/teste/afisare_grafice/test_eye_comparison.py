import unittest
import numpy as np
from matplotlib.figure import Figure
from signalstudio.eye_comparison import draw_channel_eye, native_grid
from signalstudio.analysis_core import SignalData


class EyeComparisonTests(unittest.TestCase):
    def test_distribution_stays_visible_without_generated_tracks(self):
        h=np.zeros((32,48));h[8,:]=50;h[24,:]=10
        grid=dict(hist=h,xe=np.arange(49.),ye=np.arange(33.))
        before=h.copy();ax=Figure().add_subplot()
        image,lines=draw_channel_eye(ax,grid,color='cyan',opacity=.4,fine=True)
        self.assertEqual(float(image.get_array()[0,0,3]),0.)
        self.assertAlmostEqual(float(image.get_array()[...,3].max()),.4,places=6)
        self.assertIsNone(lines);self.assertEqual(len(ax.collections),0)
        self.assertGreater(float(image.get_array()[24,:,3].max()),0.)
        np.testing.assert_array_equal(h,before)

    def test_palette_and_zero_references_are_only_display_translations(self):
        h=np.zeros((32,48));h[8,:]=50;h[24,:]=10
        grid=dict(hist=h,xe=np.arange(49.),ye=np.arange(33.))
        ax=Figure().add_subplot()
        image,_=draw_channel_eye(ax,grid,color='cyan',fine=True,heatmap=True,
            time_offset=-24,voltage_offset=-16)
        np.testing.assert_allclose(image.get_extent(),[-24,24,-16,16])
        self.assertGreater(np.ptp(image.get_array()[...,:3]),.2)
        self.assertEqual(len(ax.collections),0)

    def test_native_resolution_and_populations_are_preserved(self):
        x=np.linspace(-1e-9,3e-9,64);y=np.linspace(-.5,1.5,40)
        t,v=np.meshgrid(x,y);w=np.zeros(t.shape);w[5,:]=17;w[30,:]=11
        data=SignalData('grid','', 'eye',t.ravel(),v.ravel(),w.ravel())
        grid=native_grid(data)
        self.assertEqual(grid['hist'].shape,(40,64))
        self.assertEqual(grid['hist'].sum(),data.w.sum())
        self.assertIs(native_grid(data),grid)
        np.testing.assert_allclose((grid['xe'][:-1]+grid['xe'][1:])/2,x)


if __name__=='__main__':unittest.main()
