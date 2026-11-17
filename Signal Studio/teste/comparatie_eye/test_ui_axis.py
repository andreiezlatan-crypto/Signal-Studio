import unittest
from types import SimpleNamespace
import numpy as np
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
from signalstudio.configured_comparison import comparison_from_snapshots


def record(name,ui_ps,xunit,xmax):
    ax=Figure().subplots()
    ax.plot([0,xmax/2,xmax],[-.2,.3,-.2],label=name)
    ax.set(xlim=(0,xmax),ylim=(-.4,.4),xlabel=f'Time [{xunit}]',ylabel='Voltage [V]')
    return dict(axes=ax,domain='eye',xunit=xunit,yunit='V',ui_ps=ui_ps,
                label=name,source=SimpleNamespace(color='#2255ee'),colorbars=[],
                metrics={'peak_to_peak_v':.5},clock={})


class UIAxisTests(unittest.TestCase):
    def test_artificial_mapping_matches_reference_bounds_units_and_artists(self):
        for domain in ('eye','time'):
            a=record('Measured',1250,'ns',2.5);b=record('Simulated',400,'ps',800)
            a['domain']=b['domain']=domain
            a['axes'].set_xlim(2.5,5);a['axes'].lines[0].set_xdata([2.5,3.75,5])
            b['axes'].set_xlim(200,1000);b['axes'].lines[0].set_xdata([200,600,1000])
            a['axes'].add_patch(Rectangle((3,.1),.5,.1))
            a['axes'].annotate('marker',(3.75,.3))
            before=[r['axes'].lines[0].get_xdata().copy() for r in (a,b)]
            for reference in ('A','B'):
                target_bounds=[2.5,5] if reference=='A' else [200,1000]
                expected_x=[2.5,3.75,5] if reference=='A' else [200,600,1000]
                for mode in ('Separat','Suprapus'):
                    for common in (False,True):
                        fig,result=comparison_from_snapshots(a,b,mode,Figure(),common=common,time_reference=reference)
                        for ax in fig.axes:
                            np.testing.assert_allclose(ax.get_xlim(),target_bounds)
                            for line in ax.lines:
                                np.testing.assert_allclose(line.get_xdata(),expected_x)
                                np.testing.assert_allclose(line.get_ydata(),[-.2,.3,-.2])
                                np.testing.assert_allclose(line.get_clip_box().extents,ax.bbox.extents)
                        self.assertIn('ARTIFICIAL',result['note'])
                        self.assertAlmostEqual(result['time_mapping']['scale_factor'],3.125 if reference=='A' else .32)
                        self.assertEqual(result['xunit'],'ns' if reference=='A' else 'ps')
                        self.assertIsNone(result['rmse'])
                        self.assertTrue(any('Artificial' in ax.get_xlabel() for ax in fig.axes))
                        self.assertAlmostEqual(fig.axes[0].texts[0].xy[0],3.75 if reference=='A' else 600)
            for r,x in zip((a,b),before):np.testing.assert_array_equal(r['axes'].lines[0].get_xdata(),x)
            self.assertEqual(a['ui_ps'],1250);self.assertEqual(b['ui_ps'],400)

    def test_mapping_is_optional_and_rejects_incompatible_modes(self):
        a=record('Measured',1250,'ns',2.5);b=record('Simulated',400,'ns',.8)
        _,result=comparison_from_snapshots(a,b,'Separat',Figure())
        self.assertIsNone(result['time_mapping'])
        for extra in ({'normalize_ui':True},{'normalize_window':True},{'time_reference':'invalid'}):
            options=dict(time_reference='B');options.update(extra)
            with self.assertRaises(ValueError):comparison_from_snapshots(a,b,'Separat',Figure(),**options)
        with self.assertRaises(ValueError):comparison_from_snapshots(a,b,'Diferență',Figure(),time_reference='B')
        b['axes'].set_xlim(.8,0)
        with self.assertRaises(ValueError):comparison_from_snapshots(a,b,'Separat',Figure(),time_reference='B')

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
