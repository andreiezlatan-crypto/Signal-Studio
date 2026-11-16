"""Cold-process source startup profile; does not claim frozen Windows timings."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import cProfile
import io
import json
import pstats
import time


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--label',default='after');args=parser.parse_args()
    if not args.label.replace('_','').isalnum():raise ValueError('Invalid output label')
    out=Path(__file__).resolve().parents[1]/'rezultate/performanta';out.mkdir(parents=True,exist_ok=True)
    profile=cProfile.Profile();start=time.perf_counter();profile.enable()
    from PySide6 import QtWidgets as Q
    qt=time.perf_counter()
    from signalstudio.signal_studio import Studio
    from signalstudio.studio_workspace import StudioWorkspaceWindow
    imports=time.perf_counter()
    app=Q.QApplication([])
    with TemporaryDirectory() as temporary:
        window=StudioWorkspaceWindow(Studio,tools_directory=Path(temporary));built=time.perf_counter()
        window.show();app.processEvents();shown=time.perf_counter()
        for _ in range(3):app.processEvents()
        settled=time.perf_counter();profile.disable()
        result=dict(qt_import_s=qt-start,analysis_import_s=imports-qt,build_s=built-imports,
                    first_show_s=shown-built,settle_s=settled-shown,total_s=settled-start,
                    widgets=len(window.findChildren(Q.QWidget)))
        window.close();app.processEvents()
    (out/('startup_'+args.label+'.json')).write_text(json.dumps(result,indent=2))
    stream=io.StringIO();pstats.Stats(profile,stream=stream).strip_dirs().sort_stats('cumulative').print_stats(40)
    (out/('startup_'+args.label+'_profile.txt')).write_text(stream.getvalue())
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
