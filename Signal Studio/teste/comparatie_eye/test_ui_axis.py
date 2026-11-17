import unittest
from types import SimpleNamespace
import numpy as np
from matplotlib.figure import Figure
from signalstudio.configured_comparison import comparison_from_snapshots


def record(name,ui_ps,xunit,xmax):
    ax=Figure().subplots()
    ax.plot([0,xmax/2,xmax],[-.2,.3,-.2],label=name)
    ax.set(xlim=(0,xmax),ylim=(-.4,.4),xlabel=f'Time [{xunit}]',ylabel='Voltage [V]')
    return dict(axes=ax,domain='eye',xunit=xunit,yunit='V',ui_ps=ui_ps,
                label=name,source=SimpleNamespace(color='#2255ee'),colorbars=[],
                metrics={'peak_to_peak_v':.5},clock={})


class UIAxisTests(unittest.TestCase):
    def test_window_percentage_aligns_different_origins_and_durations(self):
        a=record('Measured',400,'ns',2.5);b=record('Simulated',400,'ns',.8)
        a['axes'].set_xlim(2.5,5)
        a['axes'].lines[0].set_xdata([2.5,3.75,5])
        for common in (False,True):
            for mode in ('Separat','Suprapus'):
                fig,result=comparison_from_snapshots(a,b,mode,Figure(),common=common,normalize_window=True)
                for ax in fig.axes:
                    np.testing.assert_allclose(ax.get_xlim(),[0,100])
                    self.assertIn('[%]',ax.get_xlabel())
                    for line in ax.lines:
                        np.testing.assert_allclose(line.get_xdata(),[0,50,100])
                        np.testing.assert_allclose(line.get_ydata(),[-.2,.3,-.2])
                self.assertIn('2.5 ns',result['note']);self.assertIn('0.8 ns',result['note'])
                self.assertTrue(result['normalized_window'])
        np.testing.assert_allclose(a['axes'].get_xlim(),[2.5,5])
        np.testing.assert_array_equal(a['axes'].lines[0].get_xdata(),[2.5,3.75,5])

    def test_different_physical_ui_have_same_width_without_changing_samples(self):
        a=record('Measured',1250,'ns',2.5)
        b=record('Simulated',400,'ps',800)
        original=[r['axes'].lines[0].get_xdata().copy() for r in (a,b)]
        for mode in ('Separat','Suprapus'):
            fig,result=comparison_from_snapshots(a,b,mode,Figure(),common=True,normalize_ui=True)
            for ax in fig.axes:
                np.testing.assert_allclose(ax.get_xlim(),[0,2])
                self.assertIn('[UI]',ax.get_xlabel())
                for line in ax.lines:
                    np.testing.assert_allclose(line.get_xdata(),[0,1,2])
                    np.testing.assert_allclose(line.get_ydata(),[-.2,.3,-.2])
            self.assertIn('1250 ps',result['note']);self.assertIn('400 ps',result['note'])
            self.assertTrue(result['normalized_ui']);self.assertEqual(result['xunit'],'UI')
        for r,x in zip((a,b),original):np.testing.assert_array_equal(r['axes'].lines[0].get_xdata(),x)

    def test_physical_time_remains_default_and_invalid_ui_is_rejected(self):
        a=record('Measured',1250,'ns',2.5);b=record('Simulated',400,'ns',.8)
        fig,result=comparison_from_snapshots(a,b,'Separat',Figure(),common=True)
        np.testing.assert_allclose(fig.axes[1].lines[0].get_xdata(),[0,.4,.8])
        np.testing.assert_allclose(fig.axes[1].get_xlim(),[0,2.5])
        self.assertFalse(result['normalized_ui'])
        for invalid in (0,-1,float('nan'),float('inf')):
            b['ui_ps']=invalid
            with self.assertRaises(ValueError):comparison_from_snapshots(a,b,'Separat',Figure(),normalize_ui=True)
        b['ui_ps']=400;a['domain']=b['domain']='time'
        with self.assertRaises(ValueError):comparison_from_snapshots(a,b,'Separat',Figure(),normalize_ui=True)


if __name__=='__main__':unittest.main()
