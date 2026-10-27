import csv
import tempfile
import unittest
from pathlib import Path
from signalstudio.ansys_converter import convert_file, suggest_channel
from signalstudio.convert_eye_csv_for_ansys import analyze_source


class IntegratedConverterTests(unittest.TestCase):
    def test_signed_waveform_units_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source=root/'source.csv';out=root/'out.csv'
            source.write_text('Time [ns],Voltage [mV]\n-2,-500\n0,0\n2,500\n')
            rows=convert_file(source,out,{},skip_zero=False)
            self.assertEqual(rows,3)
            with out.open() as f:data=list(csv.reader(f))
            self.assertAlmostEqual(float(data[1][0]),-2e-9)
            self.assertAlmostEqual(float(data[1][1]),-.5)
            self.assertIn('-500',source.read_text())

    def test_reduction_caps_points_without_losing_population(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source=root/'source.csv';out=root/'out.csv'
            source.write_text('Time_s,Voltage_V,Population\n'+''.join(f'{t},{v},{1+t+v}\n' for t in range(20) for v in range(10)))
            before=analyze_source(source)
            rows=convert_file(source,out,{},limit=50,skip_zero=False)
            after=analyze_source(out)
            self.assertLessEqual(rows,50)
            self.assertEqual(before['population'],after['population'])

    def test_source_overwrite_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            source=Path(folder)/'source.csv';text='Time_s,Voltage_V\n0,-1\n1,1\n';source.write_text(text)
            with self.assertRaises(ValueError):convert_file(source,source,{})
            self.assertEqual(source.read_text(),text)

    def test_waveform_cannot_be_reduced_as_eye_population(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source=root/'source.csv';source.write_text('Time_s,Voltage_V\n0,-1\n1,1\n')
            with self.assertRaises(ValueError):convert_file(source,root/'out.csv',{},limit=1)

    def test_preset_only_suggests_unique_channel(self):
        self.assertEqual(suggest_channel(['Time [us]','AEYEPROBE(DQ0_rx_eye) [V]'],'auto'),1)
        self.assertEqual(suggest_channel(['Time [ns]','DQ0 [mV]','Aux'],'ddr'),1)
        self.assertIsNone(suggest_channel(['Time [ns]','DQ0 [mV]','DQ1 [mV]'],'ddr'))
        self.assertEqual(suggest_channel(['Time [ns]','VDiff [mV]'],'pcie'),1)


if __name__=='__main__':unittest.main()
