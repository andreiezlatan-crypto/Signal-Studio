"""Report panels must fit outside the plot and restore the live figure on errors."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest
import numpy as np
from PIL import Image
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from signalstudio.export_settings import ExportSettings, export_figure
from signalstudio.export_report import marker_rows, measurement_rows


class ReportExportTests(unittest.TestCase):
    def make(self):
        figure=Figure(figsize=(10,6),dpi=100,layout='constrained');FigureCanvasAgg(figure)
        ax=figure.add_subplot();ax.plot([0,1],[0,1],color='orange',label='CH1 — Masurat')
        ax.set_xlabel('Timp [ns]');ax.set_ylabel('Tensiune [V]');ax.legend();figure.canvas.draw()
        report=dict(mode='Eye diagram',channel_label='CH1 — Masurat',metrics={'eye_height_observed_v':.7,'eye_hist_jitter_pp_s':140e-12},
                    markers=[dict(name='M1',t=1e-9,v=.5)],display_shift=(-.5e-9,-.2),xunit='ns',yunit='mV',xscale=1e-9,yscale=1e-3)
        return figure,ax,report

    def settings(self,**kwargs):
        return ExportSettings(width=1920,height=1080,dpi=150,measurements_table=True,legend_outside=True,markers_table=True,**kwargs)

    def test_marker_table_matches_display_units_and_references(self):
        _,_,report=self.make();rows=marker_rows(report)
        self.assertEqual(rows,[('M1','0.5','300')])
        values=dict(measurement_rows(report,'essential'))
        self.assertEqual(values['EyeJitterP2P'],'0.140000 ns')
        self.assertEqual(values['MinEyeWidth'],'N/A')

    def test_panels_are_outside_plot_and_live_state_is_restored(self):
        figure,ax,report=self.make();original=tuple(figure.axes);engine=figure.get_layout_engine()
        position=ax.get_position().bounds;bounds=(ax.get_xlim(),ax.get_ylim());font=ax.xaxis.label.get_fontsize()
        pads=(ax.xaxis.labelpad,ax.yaxis.labelpad,ax.xaxis.get_major_ticks()[0].get_pad())
        title_transform=ax.title.get_transform()
        save=figure.savefig
        def inspect(path,**kwargs):
            self.assertEqual(len(figure.axes),3)
            main,right,bottom=figure.axes
            self.assertLess(main.get_position().x1,right.get_position().x0)
            self.assertLess(bottom.get_position().y1,main.get_position().y0)
            self.assertFalse(main.get_legend().get_visible())
            texts=[t.get_text() for panel in (right,bottom) for t in panel.texts]
            self.assertIn('CARACTERISTICI SEMNAL',texts);self.assertIn('M1',texts)
            self.assertIn('LEGENDA CANALE',texts)
            figure.canvas.draw();renderer=figure.canvas.get_renderer()
            for item in (main.xaxis.label,main.yaxis.label,main.title,*right.texts,*bottom.texts):
                if not item.get_text():continue
                bbox=item.get_window_extent(renderer)
                self.assertGreaterEqual(bbox.x0,0);self.assertGreaterEqual(bbox.y0,0)
                self.assertLessEqual(bbox.x1,figure.bbox.width);self.assertLessEqual(bbox.y1,figure.bbox.height)
            return save(path,**kwargs)
        with TemporaryDirectory() as temporary,patch.object(figure,'savefig',side_effect=inspect):
            path=Path(temporary)/'report.png';export_figure(figure,path,self.settings(),report=report)
            with Image.open(path) as image:self.assertEqual(image.size,(1920,1080))
        self.assertEqual(tuple(figure.axes),original);self.assertIs(figure.get_layout_engine(),engine)
        self.assertTrue(ax.get_legend().get_visible());self.assertEqual(ax.xaxis.label.get_fontsize(),font)
        self.assertEqual(pads,(ax.xaxis.labelpad,ax.yaxis.labelpad,ax.xaxis.get_major_ticks()[0].get_pad()))
        self.assertIs(ax.title.get_transform(),title_transform)
        np.testing.assert_allclose(ax.get_position().bounds,position)
        self.assertEqual((ax.get_xlim(),ax.get_ylim()),bounds)

    def test_failed_save_removes_panels_and_restores_legend(self):
        figure,ax,report=self.make();engine=figure.get_layout_engine();size=figure.get_size_inches().copy()
        with TemporaryDirectory() as temporary,patch.object(figure,'savefig',side_effect=OSError('disk full')):
            with self.assertRaisesRegex(OSError,'disk full'):export_figure(figure,Path(temporary)/'x.png',self.settings(),report=report)
        self.assertEqual(figure.axes,[ax]);self.assertIs(figure.get_layout_engine(),engine)
        self.assertTrue(ax.get_legend().get_visible());np.testing.assert_allclose(figure.get_size_inches(),size)

    def test_vector_formats_and_transparency_preserve_report(self):
        with TemporaryDirectory() as temporary:
            figure,_,report=self.make()
            for extension in ('svg','pdf'):
                path=Path(temporary)/('report.'+extension)
                export_figure(figure,path,self.settings(format=extension),report=report)
                self.assertGreater(path.stat().st_size,1000)
            path=Path(temporary)/'transparent.png'
            export_figure(figure,path,self.settings(background='transparent'),report=report)
            with Image.open(path) as image:self.assertEqual(image.getpixel((0,0))[3],0)

    def test_too_many_markers_fail_instead_of_silent_truncation(self):
        figure,ax,report=self.make();report['markers']*=80
        with TemporaryDirectory() as temporary,self.assertRaisesRegex(ValueError,'markeri'):
            export_figure(figure,Path(temporary)/'x.png',self.settings(),report=report)
        self.assertEqual(figure.axes,[ax]);self.assertTrue(ax.get_legend().get_visible())


if __name__=='__main__':unittest.main()
