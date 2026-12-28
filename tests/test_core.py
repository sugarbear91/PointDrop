import ctypes, ctypes.util, tempfile, unittest, struct, zipfile, json
from pathlib import Path
from unittest.mock import patch
from PIL import Image,ImageDraw
from pointdrop.core import *
class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.lib=Library(self.root/"library")
        self.im=Image.new("RGBA",(32,32),(0,0,0,0));ImageDraw.Draw(self.im).rectangle((4,5,20,20),fill=(255,80,40,255))
        self.key=self.lib.add("Example",self.im,(4,5))
    def tearDown(self):self.temp.cleanup()
    def test_hotspot(self): self.assertEqual(suggest_hotspot(self.im),(4,5))
    def test_resize(self): self.assertEqual(canvas_image(self.im,128).size,(128,128))
    def test_background(self):
        im=Image.new("RGBA",(20,20),"white");ImageDraw.Draw(im).rectangle((7,7,12,12),fill="black")
        out=remove_background(im)
        self.assertEqual(out.getpixel((0,0))[3],0);self.assertEqual(out.getpixel((10,10))[3],255)
    def test_pack(self):
        self.lib.assign("Normal",self.key);p=self.root/"backup.pdrop";self.lib.export(p)
        dest=Library(self.root/"imported");self.assertEqual(dest.import_pack(p),1)
        k=dest.data["roles"]["Normal"];self.assertEqual(dest.data["items"][k]["hotspot"],[4,5]);self.assertEqual(dest.image(k).tobytes(),self.im.tobytes())
    def test_native_xcursor(self):
        path=self.root/"test.xcursor";path.write_bytes(encode_xcursor([(self.im,(4,5),0)]))
        self.assertEqual(path.read_bytes()[:4],b"Xcur")
        libname=ctypes.util.find_library("Xcursor")
        if not libname:self.skipTest("libXcursor unavailable")
        lib=ctypes.CDLL(libname)
        class XImage(ctypes.Structure):
            _fields_=[(s,ctypes.c_uint) for s in ("version","size","width","height","xhot","yhot","delay")]+[("pixels",ctypes.POINTER(ctypes.c_uint32))]
        lib.XcursorFilenameLoadImage.argtypes=[ctypes.c_char_p,ctypes.c_int];lib.XcursorFilenameLoadImage.restype=ctypes.POINTER(XImage)
        lib.XcursorImageDestroy.argtypes=[ctypes.POINTER(XImage)]
        ptr=lib.XcursorFilenameLoadImage(bytes(path),32);self.assertTrue(ptr)
        try:
            self.assertEqual((ptr.contents.width,ptr.contents.height,ptr.contents.xhot,ptr.contents.yhot),(32,32,4,5))
            self.assertEqual(ptr.contents.pixels[5*32+4],0xffff5028)
        finally:lib.XcursorImageDestroy(ptr)
    def test_roles(self):
        self.lib.assign("Normal",self.key);self.lib.assign("Move",self.key)
        name=build_theme(self.lib,"Adwaita",self.root/"icons",{"Normal":self.key})
        p=self.root/"icons"/name
        self.assertTrue((p/"cursors"/"default").is_file());self.assertFalse((p/"cursors"/"fleur").exists())
        self.assertIn("Inherits=Adwaita",(p/"index.theme").read_text())
    def test_restore(self):
        self.lib.assign("Normal",self.key)
        with patch("pointdrop.core.xfce_get",return_value="Adwaita"),patch("pointdrop.core.build_theme",return_value="PointDrop-test"),patch("pointdrop.core.xfce_set") as setter:
            apply(self.lib,{"Normal"});setter.assert_called_with("PointDrop-test")
        with patch("pointdrop.core.xfce_get",return_value="PointDrop-test"),patch("pointdrop.core.xfce_set") as setter:
            apply(self.lib,set());setter.assert_called_with("Adwaita")
        self.assertIsNone(self.lib.data["active"])
if __name__=="__main__":unittest.main()
