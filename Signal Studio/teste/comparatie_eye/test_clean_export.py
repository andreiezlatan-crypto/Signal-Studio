import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from signalstudio.export_settings import ExportSettings,export_figure
from signalstudio.plot_presentation import export_presentation


class CleanExportTests(unittest.TestCase):
    def figure(self):
        fig=Figure(layout='constrained');FigureCanvasAgg(fig);axes=fig.subplots(2,1)
        for i,ax in enumerate(axes):
            image=ax.imshow(np.arange(16).reshape(4,4),extent=(0,1,-1,1),aspect='auto')
            fig.colorbar(image,ax=ax)
            ax.plot([0,1],[0,.5],label='A' if i==0 else 'B')
            ax.legend(loc='lower left');ax.set_title('Signal')
            ax.set_xlabel('Time [ns] · Artificial ×0.32');ax.xaxis.label._ss_clean_text='Time [ns]'
            text=ax.text(.1,.2,'Processing note');text.set_gid('density_visibility_scope')
        fig.canvas.draw();return fig,axes

    def test_clean_presentation_restores_all_state_on_failure(self):
        fig,axes=self.figure();positions=[ax.get_position().bounds for ax in fig.axes]
        axes[0].get_legend().set_bbox_to_anchor((.1,.2))
        anchor=axes[0].get_legend().get_bbox_to_anchor().extents.copy()
        engine=fig.get_layout_engine();settings=ExportSettings(title=False,colorbar=False,info=False,legend_position='upper right')
        with self.assertRaisesRegex(RuntimeError,'stop'):
            with export_presentation(fig,settings):
                for ax in axes:
                    self.assertFalse(ax.title.get_visible());self.assertEqual(ax.get_xlabel(),'Time [ns]')
                    self.assertFalse(ax.texts[0].get_visible());self.assertEqual(ax.get_legend()._loc,1)
                self.assertTrue(all(not ax.get_visible() for ax in fig.axes if hasattr(ax,'_colorbar')))
                raise RuntimeError('stop')
        for ax in axes:
            self.assertTrue(ax.title.get_visible());self.assertIn('Artificial',ax.get_xlabel())
            self.assertTrue(ax.texts[0].get_visible());self.assertEqual(ax.get_legend()._loc,3)
        for ax,p in zip(fig.axes,positions):np.testing.assert_allclose(ax.get_position().bounds,p)
        self.assertIs(fig.get_layout_engine(),engine)
        np.testing.assert_allclose(axes[0].get_legend().get_bbox_to_anchor().extents,anchor)

    def test_shared_export_supports_both_legends_fonts_and_clean_axes(self):
        fig,axes=self.figure();old=[ax.get_legend() for ax in axes]
        report=dict(channels_by_axes=[[dict(channel=1,name='Measured')],[dict(channel=2,name='Simulated')]])
        settings=ExportSettings(width=1600,height=1200,dpi=150,title=False,colorbar=False,info=False,
            legend_fields=['name'],legend_position='upper right',x_font_px=22,y_font_px=24,legend_font_px=20)
        save=fig.savefig
        def inspect(*args,**kwargs):
            for ax,label in zip(axes,('Measured','Simulated')):
                self.assertEqual(ax.get_legend().get_texts()[0].get_text(),label)
                self.assertEqual(ax.get_legend()._loc,1)
                self.assertAlmostEqual(ax.xaxis.label.get_fontsize(),22*72/150)
                self.assertEqual(ax.get_xlabel(),'Time [ns]')
                renderer=fig._get_renderer()
                self.assertGreaterEqual(ax.xaxis.label.get_window_extent(renderer).y0,0)
                self.assertGreaterEqual(ax.yaxis.label.get_window_extent(renderer).x0,0)
            return save(*args,**kwargs)
        fig.savefig=inspect
        with TemporaryDirectory() as folder:
            path=Path(folder)/'clean.png';export_figure(fig,path,settings,report);self.assertGreater(path.stat().st_size,1000)
        self.assertEqual([ax.get_legend() for ax in axes],old)
        for ax in axes:self.assertIn('Artificial',ax.get_xlabel())


if __name__=='__main__':unittest.main()
