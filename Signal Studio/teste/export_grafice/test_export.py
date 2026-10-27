"""Export dimensions, backgrounds, optional layers, and GUI restoration."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from PIL import Image
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from signalstudio.export_settings import ExportSettings, export_figure, tag_artist


class ExportTests(unittest.TestCase):
    def make_figure(self):
        fig=Figure(figsize=(8,5),dpi=100,facecolor="#101722",layout="constrained")
        FigureCanvasAgg(fig)
        ax=fig.add_subplot(facecolor="#09131f")
        ax.plot([0,1],[0,1],color="#4ad9ee",label="CH1 — Masurat")
        ax.set_xlabel("Timp");ax.set_ylabel("Tensiune")
        ax.tick_params(colors="#cfdfef")
        ax.grid(True)
        ax.legend()
        fig.canvas.draw()
        return fig,ax

    def test_white_black_png_have_exact_size_and_dpi(self):
        with tempfile.TemporaryDirectory() as directory:
            for theme,pixel in (("white",(255,255,255)),("black",(0,0,0))):
                fig,ax=self.make_figure()
                path=Path(directory)/(theme+".png")
                export_figure(fig,path,ExportSettings(width=640,height=480,dpi=100,background=theme))
                with Image.open(path) as image:
                    self.assertEqual(image.size,(640,480))
                    self.assertEqual(image.convert("RGB").getpixel((0,0)),pixel)
                    self.assertAlmostEqual(image.info["dpi"][0],100,delta=.1)
                np.testing.assert_allclose(fig.get_size_inches(),[8,5])
                self.assertEqual(fig.dpi,100)
                self.assertEqual(ax.get_facecolor(),(9/255,19/255,31/255,1))

    def test_transparent_png_and_opaque_jpeg(self):
        with tempfile.TemporaryDirectory() as directory:
            fig,ax=self.make_figure()
            path=Path(directory)/"transparent.png"
            export_figure(fig,path,ExportSettings(width=640,height=480,dpi=100,background="transparent"))
            with Image.open(path) as image:
                self.assertEqual(image.getpixel((0,0))[3],0)
            path=Path(directory)/"white.jpg"
            export_figure(fig,path,ExportSettings(format="jpg",width=640,height=480,dpi=100,background="white"))
            with Image.open(path) as image:
                self.assertEqual(image.mode,"RGB")
                self.assertEqual(image.size,(640,480))

    def test_failure_restores_figure_and_annotation_layers(self):
        fig,ax=self.make_figure()
        label=tag_artist(ax.text(.3,.3,"M1",color="yellow"),"marker")
        original_size=fig.get_size_inches().copy()
        original_xlim=ax.get_xlim()
        original_color=label.get_color()
        original_layout=ax.get_in_layout()
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(fig,"savefig",side_effect=OSError("disk full")):
                with self.assertRaisesRegex(OSError,"disk full"):
                    export_figure(fig,Path(directory)/"x.png",
                                  ExportSettings(width=640,height=480,dpi=100,markers=False,font_scale=150))
        self.assertTrue(label.get_visible())
        self.assertEqual(label.get_color(),original_color)
        self.assertEqual(label.get_fontsize(),10)
        self.assertEqual(ax.get_xlim(),original_xlim)
        self.assertEqual(ax.get_in_layout(),original_layout)
        np.testing.assert_allclose(fig.get_size_inches(),original_size)

    def test_optional_layers_hidden_only_during_export(self):
        fig,ax=self.make_figure()
        marker=tag_artist(ax.text(.3,.3,"M1"),"marker")
        region=tag_artist(ax.text(.2,.2,"ROI"),"region")
        mask=tag_artist(ax.text(.1,.1,"MASK"),"mask")
        def inspect(*_,**__):
            self.assertFalse(marker.get_visible())
            self.assertFalse(region.get_visible())
            self.assertFalse(mask.get_visible())
            self.assertFalse(ax.get_legend().get_visible())
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(fig,"savefig",side_effect=inspect):
                export_figure(fig,Path(directory)/"x.png",ExportSettings(
                    markers=False,regions=False,mask=False,legend=False))
        self.assertTrue(all(x.get_visible() for x in (marker,region,mask,ax.get_legend())))

    def test_svg_pdf_export_and_invalid_jpeg_transparency(self):
        with tempfile.TemporaryDirectory() as directory:
            for fmt in ("svg","pdf"):
                fig,_=self.make_figure()
                path=Path(directory)/("export."+fmt)
                export_figure(fig,path,ExportSettings(format=fmt,width=640,height=480,dpi=100))
                self.assertGreater(path.stat().st_size,100)
        with self.assertRaisesRegex(ValueError,"JPEG"):
            ExportSettings(format="jpg",background="transparent").validate()

    def test_eye_colorbar_with_empty_tick_axis_exports(self):
        fig,ax=self.make_figure()
        image=ax.imshow(np.ones((8,12)))
        fig.colorbar(image,ax=ax)
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"eye.png"
            export_figure(fig,path,ExportSettings(width=640,height=480,dpi=100,background="white"))
            self.assertGreater(path.stat().st_size,1000)
