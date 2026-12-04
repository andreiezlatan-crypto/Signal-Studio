import io
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import patch
import numpy as np
from signalstudio.sparameter import (is_sparameter_file,load_sparameter_csv,load_sparameter_file,sparameter_metrics,validate_sparameter_data,
                                     sparameter_impedance,apply_port_extension,evaluate_limit_line,sparameter_time_domain,time_gate)
from signalstudio.sparameter import s_to_abcd,abcd_to_s,deembed_2xthru


class HeaderOnly(io.StringIO):
    def __init__(self,header):super().__init__(header);self.calls=0
    def readline(self,size=-1):
        if self.calls:raise AssertionError('Numeric data was read during type detection')
        self.calls+=1
        assert 0<size<=65537
        return super().readline(size)


class ImportDetectionTests(unittest.TestCase):
    def test_waveform_and_eye_detection_never_read_numeric_rows(self):
        for header in ('Time_s,Voltage_V\n','Time [ns],Amplitude [mV],Population\n'):
            with patch.object(Path,'open',return_value=HeaderOnly(header)):
                self.assertFalse(is_sparameter_file('large.csv'))
            with patch.object(Path,'open',return_value=HeaderOnly(header)):
                with self.assertRaisesRegex(ValueError,'antet'):load_sparameter_csv('large.csv')

    def test_sparameter_detection_is_header_only_and_supports_ansys_terms(self):
        for header in ('Frequency (GHz),S21 (dB),S12 Phase (deg)\n',
                       'Freq [GHz],dB(S(2,1)),dB(S(1,2))\n',
                       'Freq [GHz],dB(S(Diff2,Diff1)),dB(S(Diff1,Diff2))\n'):
            with patch.object(Path,'open',return_value=HeaderOnly(header)):
                self.assertTrue(is_sparameter_file('large.csv'))
        self.assertTrue(is_sparameter_file('measured.S2P'))
        with patch.object(Path,'open',side_effect=AssertionError('Not CSV')):
            self.assertFalse(is_sparameter_file('waveform.txt'))

    def test_oversized_headers_and_blank_preambles_have_a_bounded_probe(self):
        for value in ('x'*100000,'\n'*100000):
            with patch.object(Path,'open',return_value=io.StringIO(value)):
                self.assertFalse(is_sparameter_file('large.csv'))

    def test_streaming_numeric_import_preserves_db_phase_and_direction(self):
        with TemporaryDirectory() as folder:
            source=Path(folder)/'s.csv'
            source.write_text('Freq [GHz],dB(S(2,1)),Phase(S(2,1)) [deg],dB(S(1,2))\n1,-3,90,-6\n\n2,-10,180,-12\n')
            data=load_sparameter_csv(source)
        np.testing.assert_allclose(data.frequency_hz,[1e9,2e9])
        np.testing.assert_allclose(data.values[:,1,0],10**(np.array([-3,-10])/20)*np.exp(1j*np.deg2rad([90,180])))
        np.testing.assert_allclose(data.values[:,0,1],10**(np.array([-6,-12])/20))

    def test_no_huge_port_matrix_is_allocated_for_invalid_header(self):
        with TemporaryDirectory() as folder:
            source=Path(folder)/'s.csv';source.write_text('Frequency [GHz],S(9999,1)\n1,-3\n')
            with self.assertRaisesRegex(ValueError,'porturi'):load_sparameter_csv(source)

    def test_touchstone_and_csv_report_progress_and_honor_cancellation(self):
        with TemporaryDirectory() as folder:
            touchstone=Path(folder)/'trace.s2p';touchstone.write_text('# GHz S RI R 50\n1 0 0 .5 0 .5 0 0 0\n2 0 0 .4 0 .4 0 0 0\n')
            csv_path=Path(folder)/'trace.csv';csv_path.write_text('Frequency [GHz],S21 (dB)\n1,-3\n2,-6\n')
            for source in (touchstone,csv_path):
                progress=[];loaded=load_sparameter_file(source,progress=lambda done,total:progress.append((done,total)))
                self.assertEqual(len(loaded.frequency_hz),2);self.assertTrue(progress);self.assertEqual(progress[-1][0],progress[-1][1])
                cancelled=threading.Event();cancelled.set()
                with self.assertRaisesRegex(InterruptedError,'anulat'):
                    load_sparameter_file(source,cancelled=cancelled)

    def test_validation_exposes_duplicate_and_non_monotonic_frequency(self):
        frequency=np.array([1.,2.,2.,1.5])*1e9
        values=np.ones((4,2,2),dtype=complex)
        result=validate_sparameter_data(frequency,values)
        self.assertFalse(result['valid'])
        self.assertEqual(result['duplicate_frequency_count'],1)
        self.assertEqual(result['frequency_order'],'non_monotonic')
        self.assertTrue(any('duplicate' in warning for warning in result['warnings']))

    def test_metrics_are_calculated_from_original_complex_trace(self):
        frequency=np.array([1.,2.,3.,4.])*1e9
        values=10**(np.array([-6.,-3.,-9.,-12.])/20)*np.exp(1j*np.linspace(0,1,4))
        result=sparameter_metrics(frequency,values,threshold_db=-3)
        self.assertEqual(result['parameter'],'S21')
        self.assertAlmostEqual(result['maximum_db'],-3.,places=9)
        self.assertAlmostEqual(result['minimum_db'],-12.,places=9)
        self.assertEqual(result['maximum_frequency_hz'],2e9)
        self.assertEqual(result['threshold_band_start_hz'],2e9)
        self.assertEqual(result['threshold_band_stop_hz'],2e9)
        self.assertIn('group_delay_median_s',result)

    def test_reflection_metrics_are_distinguished_from_transmission_metrics(self):
        frequency=np.array([1.,2.,3.])*1e9
        values=10**(np.array([-10.,-20.,-6.])/20)
        result=sparameter_metrics(frequency,values,row=0,col=0)
        self.assertIn('return_loss_min_db',result)
        self.assertNotIn('insertion_loss_best_db',result)

    def test_rf_helpers_cover_smith_extension_limits_and_time_transform(self):
        frequency=np.linspace(0,10e9,101);values=np.full(101,.5+0j)
        impedance,admittance=sparameter_impedance(values)
        self.assertAlmostEqual(impedance[0].real,150.)
        self.assertAlmostEqual(admittance[0].real,1/150.)
        extended=apply_port_extension(frequency,values,10e-12,row=1,col=0)
        self.assertAlmostEqual(abs(extended[50]),.5)
        limits=evaluate_limit_line(frequency,20*np.log10(abs(values)),upper=-7.)
        self.assertFalse(limits['pass_']);self.assertEqual(limits['failed_points'],101)
        transformed=sparameter_time_domain(frequency,values,window='rectangular',points=128)
        self.assertTrue(transformed['bandpass']);self.assertEqual(len(transformed['time_s']),128)
        gated,info=time_gate(transformed['time_s'],transformed['response'],0,transformed['time_s'][-1]/2,'hann')
        self.assertEqual(len(gated),128);self.assertLess(info['retained_points'],128)

    def test_symmetric_2xthru_deembedding_recovers_known_network(self):
        z0=50.;count=5;fixture=np.empty((count,2,2),complex);dut=np.empty_like(fixture)
        for i in range(count):
            alpha=.08+.01*i;fixture[i]=np.array([[np.cosh(alpha),z0*np.sinh(alpha)],[np.sinh(alpha)/z0,np.cosh(alpha)]])
            dut[i]=np.array([[1.05,18.],[.004,1.02]])
        thru=abcd_to_s(np.einsum('nij,njk->nik',fixture,fixture),z0)
        measured_abcd=np.einsum('nij,njk->nik',np.einsum('nij,njk->nik',fixture,dut),fixture)
        measured=abcd_to_s(measured_abcd,z0)
        corrected,info=deembed_2xthru(measured,thru,z0)
        np.testing.assert_allclose(s_to_abcd(corrected,z0),dut,rtol=1e-8,atol=1e-8)
        self.assertEqual(info['method'],'symmetric_2xthru_abcd_sqrt')


if __name__=='__main__':unittest.main()
