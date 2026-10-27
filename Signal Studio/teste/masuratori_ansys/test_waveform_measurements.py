"""Analytic piecewise-linear signals and verified source linkage, no target fitting."""
from pathlib import Path
import tempfile
import unittest
import numpy as np
from signalstudio.analysis_core import load_signal
from signalstudio.eye_population import create_population
from signalstudio.eye_waveform import measure_waveform_eye, WaveformEyeSource
from signalstudio.population_source import link_population_source, _verified
from signalstudio.eye_measurements import EYE_FIELDS, EYE_KEYS, ordered_metric_keys, format_eye_value


def trace(jitter=False):
    n=np.arange(21);edges=n.astype(float)
    if jitter:edges+=np.where(n%4<2,-.02,.02)
    knots=np.ravel(np.column_stack([edges-.1,edges+.1]))
    volts=np.ravel(np.array([[0.,1.] if i%2==0 else [1.,0.] for i in n]))
    t=np.arange(-.15,20.151,.001)
    return t,np.interp(t,knots,volts),edges


class WaveformEyeTests(unittest.TestCase):
    def test_nrz_linear_edges_have_known_height_width_and_twenty_eighty_times(self):
        t,v,_=trace();m=measure_waveform_eye(t,v,1.,center=.5,vref=.5,auto=False)
        for key in ('eye_height_3sigma_v','eye_height_observed_v','eye_width_observed_s','eye_width_3sigma_s'):
            self.assertAlmostEqual(m[key],1.,places=10)
        self.assertAlmostEqual(m['eye_rise_20_80_s'],.12,places=10)
        self.assertAlmostEqual(m['eye_fall_80_20_s'],.12,places=10)
        self.assertAlmostEqual(m['eye_hist_jitter_rms_s'],0.,places=10)
        self.assertIsNone(m['eye_q_factor'])

    def test_known_jitter_uses_all_crossings_without_timing_histogram(self):
        t,v,edges=trace(True);m=measure_waveform_eye(t,v,1.,center=.5,vref=.5,auto=False)
        known=(edges+.5)%1-.5
        self.assertAlmostEqual(m['eye_hist_jitter_pp_s'],.04,places=10)
        self.assertAlmostEqual(m['eye_hist_jitter_rms_s'],np.std(known),places=10)
        self.assertAlmostEqual(m['eye_width_3sigma_s'],1-6*np.std(known),places=10)
        self.assertAlmostEqual(m['eye_width_observed_s'],.96,places=10)

    def test_auto_reference_is_data_driven_and_time_translation_invariant(self):
        t,v,_=trace();a=measure_waveform_eye(t,v,1.,center=.5,auto=True)
        b=measure_waveform_eye(t+100.,v,1.,origin=100.,center=.5,auto=True)
        self.assertAlmostEqual(a['vref_v'],.5,places=3)
        for key in EYE_KEYS:
            if a.get(key) is not None:self.assertAlmostEqual(a[key],b[key],places=8)

    def test_cache_does_not_return_mutable_shared_results_or_wrong_opening(self):
        t,v,_=trace();s=WaveformEyeSource(t,v)
        a=s.measure(1.,.5,.5,True);a['eye_level_zero_v']=123
        b=s.measure(1.,1.5,.5,True)
        self.assertEqual(b['eye_level_zero_v'],0.)
        self.assertAlmostEqual(b['eye_center_s'],1.5,places=8)
        self.assertEqual(len(s.cache),1)

    def test_invalid_ui_and_timestamps_do_not_create_unbounded_interpolation(self):
        t,v,_=trace()
        for bad_ui in [0.,-1.,float('nan'),1e-12]:
            with self.subTest(ui=bad_ui),self.assertRaises(ValueError):measure_waveform_eye(t,v,bad_ui)
        bad=t.copy();bad[10]=np.nan
        with self.assertRaises(ValueError):measure_waveform_eye(bad,v,1.)

    def test_units_match_axes_without_auto_prefix_changes_or_affecting_si_values(self):
        self.assertEqual(format_eye_value('eye_height_3sigma_v',.676),'0.676000 V')
        self.assertEqual(format_eye_value('eye_hist_jitter_rms_s',25.8e-12),'0.025800 ns')
        self.assertEqual(format_eye_value('eye_hist_jitter_rms_s',25.8e-12,'ps'),'25.800000 ps')
        self.assertEqual(format_eye_value('eye_height_observed_v',.9647,'ns','mV'),'964.700000 mV')
        self.assertEqual(format_eye_value('eye_hist_jitter_rms_s',None),'N/A')

    def test_canonical_thirteen_names_are_stable_and_extra_metadata_follows(self):
        names=[name for _,name in EYE_FIELDS]
        self.assertEqual(names,['EyeLevelZero','EyeLevelOne','EyeAmplitude','EyeHeight','EyeSignalToNoise','EyeOpeningFactor',
                                'EyeWidth','EyeJitterP2P','EyeJitterRMS','EyeRiseTime','EyeFallTime','MinEyeWidth','MinEyeHeight'])
        metrics={'name':'source',**{key:1 for key in reversed(EYE_KEYS)}}
        self.assertEqual(ordered_metric_keys(metrics,True)[:13],list(EYE_KEYS))


class LinkedSourceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);_verified.cache_clear()
        self.addCleanup(_verified.cache_clear)
        self.root=Path(self.tmp.name);self.raw=self.root/'original.csv';self.pop=self.root/'population.csv'
        t,v,_=trace();np.savetxt(self.raw,np.c_[t*1e-3,v],delimiter=',',header='Time [us],AEYEPROBE [V]',comments='')
        create_population(self.raw,self.pop,ui_ps=1000,bins_x=32,bins_y=16,window_uis=2,axis_mode='central')

    def test_full_grid_verification_binds_original_samples_and_never_changes_inputs(self):
        before=self.raw.read_bytes(),self.pop.read_bytes()
        d=link_population_source(load_signal(self.pop))
        self.assertIsNotNone(d.eye_source,d.eye_source_status)
        self.assertIn('toate celulele Population identice',d.eye_source.verification)
        self.assertEqual((self.raw.read_bytes(),self.pop.read_bytes()),before)
        with self.assertRaises(ValueError):d.eye_source.measure(.002,.0005,.5)

    def test_sparse_population_without_empty_rows_links_without_rebinning(self):
        create_population(self.raw,self.pop,ui_ps=1000,bins_x=32,bins_y=16,window_uis=2,axis_mode='central',include_empty=False)
        d=link_population_source(load_signal(self.pop))
        self.assertIsNotNone(d.eye_source,d.eye_source_status)

    def test_modified_source_is_rejected_even_when_length_and_histogram_total_match(self):
        text=self.raw.read_text();self.raw.write_text(text.replace('1.000000000000000000e+00','9.000000000000000000e-01'))
        d=link_population_source(load_signal(self.pop))
        self.assertIsNone(d.eye_source)
        self.assertIn('modificat',d.eye_source_status)

    def test_missing_source_keeps_histogram_usable_without_fabricated_waveform(self):
        self.raw.unlink();d=link_population_source(load_signal(self.pop))
        self.assertIsNone(d.eye_source)
        self.assertGreater(d.w.sum(),0)
        self.assertIn('lipseste',d.eye_source_status)

if __name__=='__main__':unittest.main()
