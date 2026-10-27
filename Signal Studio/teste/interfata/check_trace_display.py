"""Run with a generated Population CSV to verify and preview native rendering."""
from pathlib import Path
import sys
from PySide6.QtWidgets import QApplication
from signalstudio.analysis_core import load_signal
from signalstudio.signal_studio import Studio


def main():
    app=QApplication([]);window=Studio()
    try:
        data=load_signal(sys.argv[1]);assert data.eye_display is not None
        window.add_signal(data)
        assert window.render_style.currentText()=="Trase fine"
        window.mask_enabled.setChecked(True)
        window.render_style.setCurrentText("Celule exacte");window.render()
        keys=("population","peak_to_peak_v","eye_width_observed_s","eye_height_observed_v",
              "mask_population_hits","mask_segment_hits","mask_status")
        before={k:window.metrics[k] for k in keys}
        window.render_style.setCurrentText("Trase fine");window.render()
        after={k:window.metrics[k] for k in keys}
        assert before==after,(before,after)
        assert len(window.figure.axes[0].images)==1
        window.mask_enabled.setChecked(False);window.render()
        target=Path(__file__).resolve().parents[1]/'rezultate'/'afisare_trase'
        target.mkdir(parents=True,exist_ok=True)
        window.figure.set_size_inches(14,8)
        window.figure.savefig(target/'WRITE_trase_fine.png',dpi=130,facecolor=window.figure.get_facecolor())
        print('TRASE FINE OK: default style, cached high-resolution image, unchanged counts, eye metrics and mask results.')
    finally:window.close()


if __name__=='__main__':main()
