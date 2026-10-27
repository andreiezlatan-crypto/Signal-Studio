"""Check the read-only AEDT API contract without pretending to run AEDT on macOS."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import json,unittest
from scripts.export_aedt_eye_reference import export_reference

class ReferenceExportTests(unittest.TestCase):
    def test_exports_legend_tables_without_modifying_or_saving_reports(self):
        calls=[]
        class ReportModule:
            def GetAllReportNames(self):return ['WRITE/eye','READ']
            def ExportTableToFile(self,name,path,kind):
                calls.append((name,kind));Path(path).write_text('EyeHeight,0.676\n')
            def GetChildObject(self,name):raise RuntimeError('Properties not exposed')
        design=SimpleNamespace(GetName=lambda:'Circuit',GetModule=lambda name:ReportModule())
        project=SimpleNamespace(GetName=lambda:'Project',GetActiveDesign=lambda:design)
        desktop=SimpleNamespace(GetActiveProject=lambda:project)
        with TemporaryDirectory() as root:
            first=Path(export_reference(desktop,root));second=Path(export_reference(desktop,root))
            self.assertNotEqual(first,second)
            self.assertEqual(len(list(first.glob('*.csv'))),2)
            data=json.loads((first/'report_settings.json').read_text())
            self.assertIn('settings_unavailable',data['reports'][0])
        self.assertEqual(calls,[('WRITE/eye','Legend'),('READ','Legend')]*2)

if __name__=='__main__':unittest.main()
