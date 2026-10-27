import unittest
import numpy as np
from matplotlib.figure import Figure
from signalstudio.axis_scales import configure_ticks, validate_scales, SafeStepLocator


class AxisScaleTests(unittest.TestCase):
    def test_steps_use_physical_units(self):
        ax=Figure().add_subplot()
        ax.set_xlim(-1250,3750);ax.set_ylim(-500,1800)
        configure_ticks(ax,dict(x_ns=.5,y_v=.2),'ps','mV')
        np.testing.assert_allclose(np.diff(ax.xaxis.get_majorticklocs()),500)
        np.testing.assert_allclose(np.diff(ax.yaxis.get_majorticklocs()),200)

    def test_extreme_zoom_out_has_bounded_tick_count(self):
        self.assertLess(len(SafeStepLocator(1e-9).tick_values(-1e6,1e6)),30)

    def test_invalid_ranges_and_tiny_steps_are_rejected(self):
        valid=dict(xmin=-1.25,xmax=3.75,xstep=.5,ymin=-1.6,ymax=1.8,ystep=.2)
        validate_scales(valid)
        for changes in (dict(xmin=4),dict(ymax=-2),dict(xstep=1e-9),dict(ystep=-1),dict(xmax=float('inf'))):
            with self.subTest(changes=changes),self.assertRaises(ValueError):validate_scales(dict(valid,**changes))


if __name__=='__main__':unittest.main()
