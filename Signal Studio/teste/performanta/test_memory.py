from pathlib import Path
from tempfile import TemporaryDirectory
import gc,weakref,unittest
import numpy as np
from signalstudio.analysis_core import load_signal,weighted_stats,unit_weights,time_axis_info
from signalstudio.population_source import _weak_source_cache
from signalstudio.eye_waveform import WaveformEyeSource


class MemoryTests(unittest.TestCase):
    def test_large_unit_weights_have_constant_storage(self):
        w=unit_weights(8388576)
        self.assertEqual(w.strides,(0,));self.assertEqual(w.base.nbytes,8)
        self.assertFalse(w.flags.writeable);self.assertEqual(float(w.sum()),8388576.)

    def test_chunked_statistics_match_full_weighted_reference_and_filtering(self):
        rng=np.random.default_rng(32);v=rng.normal(size=600003);w=rng.uniform(.1,5.,len(v))
        v[5]=np.nan;w[13]=np.inf;w[25]=-1;w[39]=0
        good=np.isfinite(v)&np.isfinite(w)&(w>0);x=v[good];wt=w[good];mean=np.average(x,weights=wt)
        actual=weighted_stats(v,w)
        expected=[x.min(),x.max(),np.ptp(x),mean,np.sqrt(np.average(x*x,weights=wt)),np.sqrt(np.average((x-mean)**2,weights=wt)),wt.sum()]
        np.testing.assert_allclose([actual[k] for k in ['min_v','max_v','peak_to_peak_v','mean_v','rms_v','std_v','population']],expected,rtol=1e-12,atol=1e-14)
        self.assertEqual(weighted_stats([1,2],[0,-1]),{})

    def test_scalar_and_broadcast_weights_match_dense_arrays(self):
        v=np.arange(1000.)
        for a,b in [(None,np.ones(len(v))),(unit_weights(len(v)),np.ones(len(v))),(2.,np.full(len(v),2.))]:
            x=weighted_stats(v,a);y=weighted_stats(v,b)
            for key in x:self.assertAlmostEqual(x[key],y[key])

    def test_integer_weighted_moments_do_not_overflow_int64(self):
        v=np.array([10**10,2*10**10],dtype=np.int64);w=np.array([10**10,10**10],dtype=np.int64)
        m=weighted_stats(v,w)
        self.assertEqual(m['mean_v'],1.5e10);self.assertEqual(m['std_v'],.5e10)

    def test_time_axis_chunk_boundaries_and_duplicate_are_checked(self):
        t=np.arange(600002,dtype=float)*.125
        ordered,step=time_axis_info(t);self.assertTrue(ordered);self.assertEqual(step,.125)
        t[250000]=t[249999];self.assertFalse(time_axis_info(t)[0])

    def test_ansys_import_retains_one_numeric_buffer_and_no_dense_unit_vector(self):
        with TemporaryDirectory() as folder:
            p=Path(folder)/'signal.csv';p.write_text('"Time [us]","AEYEPROBE(DQ0) [V]"\n0,1\n1,2\n2,3\n')
            d=load_signal(p)
        self.assertIs(d.t.base,d.v.base);self.assertEqual(d.w.strides,(0,))
        np.testing.assert_allclose(d.t,[0,1e-6,2e-6]);np.testing.assert_array_equal(d.v,[1,2,3])

    def test_verified_cache_does_not_keep_deleted_waveforms_alive(self):
        calls=[]
        @_weak_source_cache
        def source(key):
            calls.append(key);return WaveformEyeSource(np.arange(1000.),np.zeros(1000))
        first=source('memory-test');self.assertIs(source('memory-test'),first)
        reference=weakref.ref(first);del first;gc.collect();self.assertIsNone(reference())
        second=source('memory-test');self.assertEqual(len(calls),2);del second;source.cache_clear()

if __name__=='__main__':unittest.main()
