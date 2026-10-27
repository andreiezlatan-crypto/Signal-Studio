"""Imported bin centres must not be reused as outer histogram boundaries."""
import unittest
import numpy as np
from signalstudio.analysis_core import eye_histogram, eye_metrics


class NativeGridTests(unittest.TestCase):
    def test_centres_keep_their_original_cell_edges_and_counts(self):
        x=np.arange(4)*.25e-9;y=np.array([-.5,0.,.5]);xx,yy=np.meshgrid(x,y)
        weights=np.arange(12).reshape(3,4)+1
        h,xe,ye=eye_histogram(xx.ravel(),yy.ravel(),weights.ravel(),bins=(512,256))
        np.testing.assert_array_equal(h,weights)
        np.testing.assert_allclose(xe,np.arange(5)*.25e-9-.125e-9,rtol=0,atol=1e-24)
        np.testing.assert_allclose(ye,[-.75,-.25,.25,.75])

    def test_reduction_merges_native_cells_without_changing_full_extent(self):
        x=np.arange(8)*1e-12;y=np.arange(4)*.1;xx,yy=np.meshgrid(x,y);weights=np.arange(32).reshape(4,8)
        h,xe,ye=eye_histogram(xx.ravel(),yy.ravel(),weights.ravel(),bins=(4,2))
        expected=weights.reshape(2,2,4,2).sum(axis=(1,3))
        np.testing.assert_array_equal(h,expected)
        self.assertEqual(float(h.sum()),float(weights.sum()))
        np.testing.assert_allclose(xe[[0,-1]],[-.5e-12,7.5e-12]);np.testing.assert_allclose(ye[[0,-1]],[-.05,.35])

    def test_gap_uses_cell_edges_rather_than_artificially_shrunk_axis(self):
        x=np.arange(8)*1e-12;y=np.arange(5)*.1;xx,yy=np.meshgrid(x,y);weights=np.zeros((5,8))
        weights[0,:]=10;weights[-1,:]=10;weights[:,0]=10;weights[:,-1]=10
        h,xe,ye=eye_histogram(xx.ravel(),yy.ravel(),weights.ravel())
        result=eye_metrics(h,xe,ye,3.5e-12,.2)
        self.assertAlmostEqual(result['eye_width_observed_s']/1e-12,6.)
        self.assertAlmostEqual(result['eye_height_observed_v'],.3)


if __name__=='__main__':unittest.main()
