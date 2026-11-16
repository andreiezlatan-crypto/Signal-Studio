import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import numpy as np
from signalstudio.sparameter import is_sparameter_file,load_sparameter_csv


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


if __name__=='__main__':unittest.main()
