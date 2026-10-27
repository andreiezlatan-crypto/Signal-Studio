import csv
import tempfile
import unittest
from pathlib import Path
import numpy as np
from signalstudio.eye_population import create_population, parse_ui_duration
from signalstudio.analysis_core import load_signal
from signalstudio.population_metadata import read_metadata, save_metadata


class PopulationCreationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.source=self.root/'WRITE.csv';self.dest=self.root/'eye.csv'
        self.source.write_text('"Time [us]","AEYEPROBE(DQ0) [V]"\n'+''.join(
            f'{i*.000078125:.12g},{1.5 if i%32<16 else .25}\n' for i in range(128)))

    def test_counts_are_real_occupancies_and_total_is_preserved(self):
        result=create_population(self.source,self.dest,ui_ps=2500,bins_x=256,bins_y=8)
        values=np.loadtxt(self.dest,delimiter=',',skiprows=1)
        self.assertEqual(result['bins_x'],32)
        self.assertEqual(result['rows'],256)
        self.assertEqual(result['population_total'],128)
        self.assertEqual(int(values[:,2].sum()),128)
        counts=values[:,2].reshape(32,8)
        np.testing.assert_array_equal(counts[:16,7],np.full(16,4))
        np.testing.assert_array_equal(counts[16:,0],np.full(16,4))
        self.assertEqual(load_signal(self.dest).kind,'eye')

    def test_omitting_empty_cells_preserves_all_samples(self):
        result=create_population(self.source,self.dest,ui_ps=2500,bins_y=8,include_empty=False)
        self.assertEqual(result['rows'],32)
        self.assertEqual(np.loadtxt(self.dest,delimiter=',',skiprows=1)[:,2].sum(),128)

    def test_ignore_start_is_relative_to_first_sample(self):
        result=create_population(self.source,self.dest,ui_ps=2500,bins_y=8,discard_initial_ns=2.5)
        self.assertEqual(result['ignored_samples'],32)
        self.assertEqual(result['population_total'],96)

    def test_offset_and_output_voltage_remain_in_si(self):
        result=create_population(self.source,self.dest,ui_ps=2500,origin_ps=1250,bins_y=8)
        values=np.loadtxt(self.dest,delimiter=',',skiprows=1)
        self.assertTrue(np.all(values[:,0]>=0) and np.all(values[:,0]<2.5e-9))
        self.assertGreater(values[:,1].min(),0)
        self.assertLessEqual(values[:,1].max(),1.5)
        self.assertEqual(result['population_total'],128)

    def test_invalid_settings_do_not_replace_existing_file(self):
        self.dest.write_text('existing result')
        for params in (dict(ui_ps=0),dict(ui_ps=2500,bins_x=1),dict(ui_ps=2500,discard_initial_ns=1000)):
            with self.subTest(params=params),self.assertRaises(ValueError):create_population(self.source,self.dest,**params)
            self.assertEqual(self.dest.read_text(),'existing result')

    def test_source_cannot_be_overwritten(self):
        before=self.source.read_bytes()
        with self.assertRaises(ValueError):create_population(self.source,self.source,ui_ps=2500)
        self.assertEqual(self.source.read_bytes(),before)

    def test_already_folded_grid_is_not_reinterpreted_as_waveform(self):
        self.source.write_text('Time_s,Voltage_V,Population\n0,-1,20\n0,1,20\n1,-1,10\n1,1,10\n')
        with self.assertRaises(ValueError):create_population(self.source,self.dest,ui_ps=2500)
        self.assertFalse(self.dest.exists())

    def test_calculator_accepts_ansys_scientific_units_and_decimal_comma(self):
        for value in ('2.5e-9','2.5e-9 s','2,5 ns','2500 ps','0.0025 us','2500000 fs'):
            with self.subTest(value=value):self.assertEqual(parse_ui_duration(value),2500.)
        self.assertEqual(parse_ui_duration('2500','ps'),2500.)
        for value in ('0','-2.5 ns','nan','inf','2 ns + 3 ns','__import__(os)'):
            with self.subTest(value=value),self.assertRaises(ValueError):parse_ui_duration(value)

    def test_two_ui_uses_consecutive_windows_without_doubling_population(self):
        result=create_population(self.source,self.dest,ui_ps=2500,bins_y=8,window_uis=2)
        values=np.loadtxt(self.dest,delimiter=',',skiprows=1)
        self.assertEqual(result['bins_x'],64)
        self.assertEqual(result['window_ps'],5000)
        self.assertEqual(result['rows'],512)
        self.assertEqual(result['population_total'],128)
        self.assertEqual(values[:,2].sum(),128)
        self.assertTrue(np.all(values[:,0]>=0) and np.all(values[:,0]<5e-9))

    def test_auto_center_aligns_concentrated_transition_phase(self):
        index=np.arange(2048);time=index*39.0625e-12;ui=2.5e-9
        bits=np.floor((index-16)/64).astype(int)
        voltage=np.where(bits%2==0,1.5,.25)
        self.source.write_text('Time [us],AEYEPROBE(DQ0) [V]\n'+''.join(
            f'{t/1e-6:.14g},{v}\n' for t,v in zip(time,voltage)))
        result=create_population(self.source,self.dest,ui_ps=2500,window_uis=2,auto_center=True,bins_y=8)
        self.assertTrue(result['auto_center_applied'])
        self.assertGreater(result['auto_center_concentration'],.99)
        self.assertAlmostEqual(result['origin_ps'],(16-.5)*39.0625,places=5)
        self.assertEqual(result['population_total'],2048)

    def test_uncertain_centering_keeps_manual_origin(self):
        result=create_population(self.source,self.dest,ui_ps=2500,origin_ps=300,auto_center=True)
        self.assertFalse(result['auto_center_applied'])
        self.assertEqual(result['origin_ps'],300)
        self.assertEqual(result['population_total'],128)

    def test_central_window_has_negative_time_and_one_central_opening(self):
        result=create_population(self.source,self.dest,ui_ps=2500,window_uis=2,axis_mode='central',bins_y=8)
        values=np.loadtxt(self.dest,delimiter=',',skiprows=1)
        self.assertEqual(result['time_min_ps'],-1250.)
        self.assertAlmostEqual(result['time_max_ps'],3750.)
        self.assertEqual(result['eye_center_ps'],1250.)
        self.assertTrue(np.any(values[:,0]<0))
        self.assertEqual(values[:,2].sum(),128)
        data=load_signal(self.dest)
        self.assertEqual(data.initial_view['ui_ps'],2500)
        self.assertEqual(data.initial_view['time_start_ps'],-1250)
        self.assertEqual(data.initial_view['eye_center_ps'],1250)
        self.assertTrue(data.initial_view['fit_all'])

    def test_single_ui_can_be_centered_on_zero(self):
        result=create_population(self.source,self.dest,ui_ps=2500,axis_mode='central',bins_y=8)
        self.assertEqual(result['eye_center_ps'],0)
        self.assertEqual(result['time_min_ps'],-1250)
        self.assertEqual(result['time_max_ps'],1250)
        self.assertEqual(result['population_total'],128)

    def test_metadata_migrates_legacy_positive_grid_without_editing_csv(self):
        result=create_population(self.source,self.dest,ui_ps=2500,window_uis=2,bins_y=8)
        original=self.dest.read_bytes()
        result.update(axis_mode='central',csv_coordinates='from_zero',time_min_ps=-1250.,time_max_ps=3750.,eye_center_ps=1250.)
        save_metadata(self.dest,result)
        data=load_signal(self.dest)
        self.assertLess(data.t.min(),0)
        self.assertLess(data.t.max(),3.75e-9)
        self.assertEqual(data.w.sum(),128)
        self.assertEqual(self.dest.read_bytes(),original)

    def test_stale_metadata_is_not_used_for_changed_csv(self):
        create_population(self.source,self.dest,ui_ps=2500,window_uis=2,bins_y=8)
        self.assertIsNotNone(read_metadata(self.dest))
        self.dest.write_text(self.dest.read_text()+'\n')
        self.assertIsNone(read_metadata(self.dest))


if __name__=='__main__':unittest.main()
