import csv
from decimal import Decimal
from pathlib import Path
import sqlite3
import tempfile
import unittest
from signalstudio.aedt_lossless.prepare_import import prepare_bundle, digest, verify_table
from signalstudio.aedt_lossless.lossless_grid import import_into_database
from signalstudio.aedt_lossless.aedt_native import run, validate_bundle


class LosslessTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.source=self.root/'scope.csv';self.output=self.root/'output'
        self.source.write_text('Time_s,Voltage_V,Population\n'
            '0.0000000000000000001234567890123456789,-0.70000000000000000001,0\n'
            '0.0000000000000000001234567890123456789,0.8,9007199254740993\n'
            '-1e-9,-0.70000000000000000001,7\n-1e-9,0.8,0\n')
    def prepare(self):return prepare_bundle(self.source,self.output,block_columns=1,progress=lambda _:None)

    def test_every_decimal_and_zero_survives_and_source_is_byte_exact(self):
        original=self.source.read_bytes();manifest=self.prepare()
        self.assertEqual(manifest['rows'],4);self.assertEqual(manifest['checked_cells'],4)
        self.assertEqual(manifest['zero_rows'],2);self.assertEqual(Decimal(manifest['population']),Decimal(9007199254741000))
        with self.source.open() as f:expected={tuple(map(Decimal,row)) for row in list(csv.reader(f))[1:]}
        with (self.output/'eye_integral.tab').open() as f:actual={tuple(map(Decimal,row)) for row in list(csv.reader(f,delimiter='\t'))[1:]}
        self.assertEqual(actual,expected)
        self.assertEqual((self.output/manifest['source_copy']).read_bytes(),original)
        self.assertEqual(self.source.read_bytes(),original)
        self.assertEqual(manifest['master_sha256'],manifest['block_reassembly_sha256'])
        self.assertEqual(sum(p['rows'] for p in manifest['blocks']),4)

    def test_lecroy_decimal_axes_and_offsets_are_exact(self):
        self.source.write_text('scope export,,,\n%Time_Per_Column,Time_of_Column_0,Volts_Per_Row,Voltage_of_Row_0\n'
            '%Time_at_Grid_Start,Time_at_Grid_Stop,Voltage_at_Grid_Bottom,Voltage_at_Grid_Top\n'
            '%Number_of_Rows_in_Grid,Index_of_First_Row_in_Grid,Number_of_Cols_in_Grid,Index_of_First_Column_in_Grid\n'
            '%Max_Population,Total_Columns,Total_Rows,\n'
            '0.0000000000000000007,-0.000000000000000003,0.01234567890123456789,-0.9\n'
            '0,0,0,0\n2,3,3,2\n9,10,10,\n0,1,2\n3,4,5\n')
        m=self.prepare();self.assertEqual(m['rows'],6)
        with (self.output/'eye_integral.tab').open() as f:values=[tuple(map(Decimal,row)) for row in list(csv.reader(f,delimiter='\t'))[1:]]
        self.assertEqual(values[0][0],Decimal('-0.0000000000000000016'))
        self.assertEqual(values[0][1],Decimal('-0.86296296329629629633'))
        self.assertEqual(sum(p for t,v,p in values),15)

    def test_validation_detects_changed_cells_even_with_same_total(self):
        self.prepare();db=sqlite3.connect(':memory:');self.addCleanup(db.close)
        source=import_into_database(self.source,db)
        master=self.output/'eye_integral.tab';text=master.read_text();text=text.replace('\t7\n','\t6\n').replace('\t0\n','\t1\n',1);master.write_text(text)
        with self.assertRaises(ValueError):verify_table(master,db,source)

    def test_waveform_and_duplicate_cells_are_refused(self):
        for text in ('Time_s,Voltage_V\n0,1\n1,2\n','Time_s,Voltage_V,Population\n0,1,2\n0,1,3\n'):
            self.source.write_text(text)
            with self.assertRaises((ValueError,sqlite3.Error)):self.prepare()
            self.assertFalse(self.output.exists())

    def test_existing_output_is_not_overwritten(self):
        self.output.mkdir();(self.output/'keep').write_text('original')
        with self.assertRaises(ValueError):self.prepare()
        self.assertEqual((self.output/'keep').read_text(),'original')

    def test_native_import_uses_full_table_two_sweeps_and_optional_link(self):
        m=self.prepare();calls=[]
        class Design:
            def ImportData(self,*args):calls.append(args)
        class Project:
            def InsertDesign(self,*args):pass
            def SetActiveDesign(self,*args):return Design()
        class Desktop:
            def NewProject(self):return Project()
            def AddMessage(self,*args):pass
        run(Desktop(),str(self.output),'link')
        self.assertEqual(Path(calls[0][1]).name,'eye_integral.tab');self.assertTrue(calls[0][2])
        config=calls[0][0][2];self.assertEqual(config[config.index('Sweep:=')+1],2)
        self.assertEqual(config[config.index('RowsToRead:=')+1],-1)
        self.assertEqual(validate_bundle(str(self.output),'link')[2],4)
        run(Desktop(),str(self.output),'first_block');self.assertEqual(validate_bundle(str(self.output),'first_block')[2],2)
        (self.output/'eye_integral.tab').write_text('tampered')
        with self.assertRaises(ValueError):validate_bundle(str(self.output),'link')


if __name__=='__main__':unittest.main()
