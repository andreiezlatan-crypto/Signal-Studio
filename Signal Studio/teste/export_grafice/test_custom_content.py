"""Custom report rows, per-channel legends and pixel fonts must restore live state."""
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from signalstudio.export_settings import ExportSettings, export_figure
from signalstudio.export_report import measurement_rows
from signalstudio.appearance import AppearanceSettings, stylesheet


class CustomReportTests(unittest.TestCase):
    def make(self):
        figure=Figure(figsize=(10,6),dpi=100,layout='constrained');FigureCanvasAgg(figure)
        ax=figure.add_subplot();ax.plot([0,1],[0,1],label='CH1 — Measured');ax.plot([0,1],[.1,.9],label='CH2 — Simulated')
        ax.set_xlabel('Time');ax.set_ylabel('Voltage');ax.set_title('Comparison');ax.legend();figure.canvas.draw()
        report=dict(mode='Eye diagram',channel_label='CH1 — Measured',metrics=dict(peak_to_peak_v=.8,eye_height_observed_v=.7),
                    markers=[],channels=[dict(channel=1,name='Measured',role='Masurat',opacity=.7,style='Trase fine'),
                                         dict(channel=2,name='Simulated',role='Simulat',opacity=.8,style='Trase fine')])
        return figure,ax,report

    def test_selected_measurements_and_hide_unavailable(self):
        _,_,report=self.make();keys=['peak_to_peak_v','eye_height_observed_v','eye_hist_jitter_pp_s']
        self.assertEqual(len(measurement_rows(report,'custom',keys)),3)
        self.assertEqual(len(measurement_rows(report,'custom',keys,True)),2)
        settings=ExportSettings(measurement_detail='custom',measurement_keys=keys,hide_unavailable=True)
        self.assertEqual(ExportSettings.from_dict(asdict(settings)),settings)
        with self.assertRaises(ValueError):ExportSettings(measurement_detail='custom',measurement_keys=['missing']).validate()

    def test_filtered_legend_restores_the_original_object_even_on_failure(self):
        figure,ax,report=self.make();old=ax.get_legend()
        settings=ExportSettings(legend_fields=['channel','name'],legend_channel_ids=[2])
        def inspect(*args,**kwargs):
            self.assertIsNot(ax.get_legend(),old)
            self.assertEqual([text.get_text() for text in ax.get_legend().get_texts()],['CH2 · Simulated'])
            raise OSError('disk full')
        with TemporaryDirectory() as folder,patch.object(figure,'savefig',side_effect=inspect):
            with self.assertRaises(OSError):export_figure(figure,Path(folder)/'x.png',settings,report)
        self.assertIs(ax.get_legend(),old);self.assertTrue(old.get_visible())
        self.assertEqual([text.get_text() for text in old.get_texts()],['CH1 — Measured','CH2 — Simulated'])

    def test_absolute_fonts_restore_ticks_and_labels(self):
        figure,ax,report=self.make();old_tick=ax.xaxis.get_major_ticks()[0].label1.get_fontsize();old_label=ax.xaxis.label.get_fontsize()
        settings=ExportSettings(axis_font_px=24,title_font_px=30,legend_font_px=20)
        def inspect(*args,**kwargs):
            self.assertAlmostEqual(ax.xaxis.label.get_fontsize(),24*72/settings.dpi)
            self.assertAlmostEqual(ax.title.get_fontsize(),30*72/settings.dpi)
            self.assertAlmostEqual(ax.get_legend().get_texts()[0].get_fontsize(),20*72/settings.dpi)
            self.assertAlmostEqual(ax.xaxis.get_major_ticks()[0].label1.get_fontsize(),24*72/settings.dpi)
        with TemporaryDirectory() as folder,patch.object(figure,'savefig',side_effect=inspect):export_figure(figure,Path(folder)/'x.png',settings,report)
        self.assertEqual(ax.xaxis.get_major_ticks()[0].label1.get_fontsize(),old_tick)
        self.assertEqual(ax.xaxis.label.get_fontsize(),old_label)

    def test_independent_x_y_export_fonts_and_legacy_roundtrip(self):
        figure,ax,report=self.make();old=(ax.xaxis.label.get_fontsize(),ax.yaxis.label.get_fontsize())
        settings=ExportSettings(x_font_px=20,y_font_px=32)
        def inspect(*args,**kwargs):
            self.assertAlmostEqual(ax.xaxis.label.get_fontsize(),20*72/settings.dpi)
            self.assertAlmostEqual(ax.yaxis.label.get_fontsize(),32*72/settings.dpi)
        with TemporaryDirectory() as folder,patch.object(figure,'savefig',side_effect=inspect):export_figure(figure,Path(folder)/'x.png',settings,report)
        self.assertEqual((ax.xaxis.label.get_fontsize(),ax.yaxis.label.get_fontsize()),old)
        legacy=ExportSettings.from_dict({'axis_font_px':24})
        self.assertEqual(legacy.axis_font_px,24);self.assertEqual(legacy.x_font_px,0);self.assertEqual(legacy.y_font_px,0)

    def test_no_selected_channels_does_not_restore_them_in_external_legend(self):
        figure,ax,report=self.make();old=ax.get_legend()
        with TemporaryDirectory() as folder,patch.object(figure,'savefig',side_effect=lambda *a,**k:self.assertIsNone(ax.get_legend())):
            export_figure(figure,Path(folder)/'x.png',ExportSettings(legend_channel_ids=[],legend_outside=True),report)
        self.assertIs(ax.get_legend(),old)

    def test_appearance_validation_and_font_scale(self):
        for theme in ('blue','white','black'):
            settings=AppearanceSettings(theme=theme,font_px=16);settings.validate()
            self.assertIn('16px',stylesheet('QWidget {font-size:12px; color:#dce7f5;}',settings))
        with self.assertRaises(ValueError):AppearanceSettings(theme='unknown').validate()
        with self.assertRaises(ValueError):AppearanceSettings(font_px=30).validate()


if __name__=='__main__':unittest.main()
