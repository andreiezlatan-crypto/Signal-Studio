import unittest
import numpy as np
from signalstudio.sparameter import minmax_display_indices,visible_display_indices


class SParameterDisplayTests(unittest.TestCase):
    def test_short_series_keeps_every_sample(self):
        values=np.arange(20.)
        np.testing.assert_array_equal(minmax_display_indices(values,max_points=32),np.arange(20))

    def test_decimation_keeps_endpoints_and_every_bin_extreme(self):
        values=np.zeros(1001);values[::2]=np.arange(0,1001,2);values[1::2]=-np.arange(1,1001,2)
        indices=minmax_display_indices(values,max_points=102)
        self.assertEqual(indices[0],0);self.assertEqual(indices[-1],len(values)-1);self.assertLessEqual(len(indices),102)
        bins=max(1,(102-2)//2);edges=np.linspace(0,len(values),bins+1,dtype=np.intp)
        for start,end in zip(edges[:-1],edges[1:]):
            chunk=values[start:end]
            self.assertIn(start+int(np.argmin(chunk)),indices)
            self.assertIn(start+int(np.argmax(chunk)),indices)

    def test_real_and_imaginary_extrema_share_one_bounded_index_set(self):
        real=np.sin(np.arange(10000.)/17);imag=np.cos(np.arange(10000.)/23)
        real[4123]=9;imag[8777]=-11
        indices=minmax_display_indices(real,imag,max_points=1000)
        self.assertLessEqual(len(indices),1000);self.assertIn(4123,indices);self.assertIn(8777,indices)

    def test_nonfinite_samples_do_not_break_decimation(self):
        values=np.linspace(-1,1,2000);values[::3]=np.nan;values[333]=12
        indices=minmax_display_indices(values,max_points=300)
        self.assertLessEqual(len(indices),300);self.assertIn(333,indices)

    def test_mismatched_series_are_rejected(self):
        with self.assertRaisesRegex(ValueError,'aceeași lungime'):
            minmax_display_indices(np.arange(4),np.arange(5))

    def test_zoom_uses_full_resolution_in_the_visible_window(self):
        frequency=np.linspace(1,11,10001);values=np.sin(frequency*70);values[5555]=12
        indices=visible_display_indices(frequency,values,limits=(6.5,6.7),max_points=1000)
        self.assertIn(5555,indices);self.assertGreaterEqual(frequency[indices].min(),6.5-0.0011)
        self.assertLessEqual(frequency[indices].max(),6.7+0.0011);self.assertLessEqual(len(indices),1000)

    def test_zoom_keeps_frequency_order_for_descending_sweeps(self):
        frequency=np.linspace(11,1,10001);values=np.cos(frequency*33)
        indices=visible_display_indices(frequency,values,limits=(6.5,6.7),max_points=1000)
        self.assertTrue(np.all(np.diff(indices)>=0));self.assertGreater(frequency[indices[0]],frequency[indices[-1]])
        self.assertGreaterEqual(frequency[indices[0]],6.5-0.0011);self.assertLessEqual(frequency[indices[-1]],6.7+0.0011)

    def test_nonmonotonic_sweep_falls_back_to_safe_global_decimation(self):
        frequency=np.linspace(1,11,10001);frequency[5000]=frequency[4998]
        indices=visible_display_indices(frequency,np.sin(frequency),limits=(8,9),max_points=200)
        self.assertLessEqual(len(indices),200);self.assertEqual(indices[0],0);self.assertEqual(indices[-1],len(frequency)-1)


if __name__=='__main__':unittest.main()
