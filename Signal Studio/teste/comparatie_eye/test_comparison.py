import unittest
from types import SimpleNamespace
import numpy as np
from PySide6 import QtWidgets as Q
from signalstudio.analysis_core import SignalData
from signalstudio.analysis_compare import comparison_figure, ComparisonDialog


def eye(name, amplitude):
    x=np.linspace(0,125e-12,40);y=np.linspace(-amplitude,amplitude,30)
    xx,yy=np.meshgrid(x,y);weights=np.zeros(xx.shape)
    weights[4,:]=4;weights[-5,:]=10
    return SignalData(name,'','eye',xx.ravel(),yy.ravel(),weights.ravel())


class EyeComparisonTests(unittest.TestCase):
    def test_shared_scales_preserve_absolute_voltage_and_population(self):
        a=eye('Measured',.4);b=eye('Simulated',.15)
        before=[s.w.copy() for s in (a,b)]
        for mode in ('Suprapus','Separat'):
            fig,result=comparison_figure(a,b,mode)
            self.assertIsNone(result['rmse'])
            self.assertGreater(result['layers'][0]['peak_to_peak'],2*result['layers'][1]['peak_to_peak'])
            self.assertEqual(sum(len(ax.images) for ax in fig.axes),2)
            self.assertEqual(len(fig.axes),2 if mode=='Separat' else 1)
            for ax in fig.axes:
                np.testing.assert_allclose(ax.get_ylim(),fig.axes[0].get_ylim())
                np.testing.assert_allclose(ax.get_xlim(),fig.axes[0].get_xlim())
            for s,w in zip((a,b),before):np.testing.assert_array_equal(s.w,w)
        with self.assertRaisesRegex(ValueError,'2D'):comparison_figure(a,b,'Diferență')

    def test_mixed_waveform_and_population_use_explicit_ui_without_rescaling_grid(self):
        a=eye('Measured',.4)
        t=np.linspace(0,10e-9,6001);v=.15*np.sin(2*np.pi*t/250e-12)
        b=SignalData('Simulated','','waveform',t,v,np.ones_like(t))
        fig,result=comparison_figure(a,b,ui_s=125e-12)
        self.assertEqual(len(fig.axes[0].images),2)
        self.assertIn('125 ps',result['note'])
        self.assertAlmostEqual(result['layers'][1]['peak_to_peak'],np.ptp(v))
        with self.assertRaises(ValueError):comparison_figure(a,b,ui_s=0)

    def test_dialog_includes_eye_and_clears_invalid_comparison(self):
        app=Q.QApplication.instance() or Q.QApplication([])
        w=Q.QWidget();a=eye('Measured',.4);b=eye('Simulated',.15)
        a.role='Masurat';b.role='Simulat'
        w.active=SimpleNamespace(studio=SimpleNamespace(signals=[a,b],
            mode=SimpleNamespace(currentText=lambda:'Eye diagram'),ui=SimpleNamespace(value=lambda:125)))
        dialog=ComparisonDialog(w)
        try:
            self.assertEqual(len(dialog.sources),2)
            self.assertTrue(dialog.export.isEnabled(),dialog.summary.text())
            self.assertFalse(dialog.mode.model().item(2).isEnabled())
            self.assertNotIn('RMSE:',dialog.summary.text())
            dialog.mode.setCurrentText('Separat');dialog.canvas.draw()
            self.assertEqual(len(dialog.canvas.figure.axes),2)
            dialog.b.setCurrentIndex(dialog.a.currentIndex())
            self.assertFalse(dialog.export.isEnabled())
            self.assertEqual(len(dialog.canvas.figure.axes),0)
        finally:dialog.close();w.close();app.processEvents()


if __name__=='__main__':unittest.main()
