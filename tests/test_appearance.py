"""Presentation regression checks independent of a live graphical session."""
import unittest
from types import SimpleNamespace
import cairo
from pointdrop.app import Editor
from pointdrop.appearance import CSS
from gi.repository import Gtk

class AppearanceTests(unittest.TestCase):
    def test_stylesheet_parses_without_gtk_css_errors(self):
        provider=Gtk.CssProvider()
        errors=[]
        provider.connect("parsing-error",lambda _,section,error:errors.append(str(error)))
        provider.load_from_data(CSS)
        self.assertEqual(errors,[])
    def test_empty_editor_paints_both_palettes_at_minimum_size(self):
        for width,height in ((300,120),(640,300)):
            pixels=[]
            for dark in (True,False):
                surface=cairo.ImageSurface(cairo.FORMAT_ARGB32,width,height)
                editor=SimpleNamespace(app=SimpleNamespace(dark=dark,source=None),
                    get_allocated_width=lambda:width,get_allocated_height=lambda:height,
                    geometry="old")
                Editor.draw(editor,None,cairo.Context(surface))
                self.assertIsNone(editor.geometry)
                surface.flush()
                pixels.append(bytes(surface.get_data()[:4]))
            self.assertNotEqual(pixels[0],pixels[1])
            self.assertEqual(pixels[0][3],255)
            self.assertEqual(pixels[1][3],255)

if __name__=="__main__":unittest.main()
