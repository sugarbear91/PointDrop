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
    def test_hotspot_mapping(self):
        self.assertEqual(map_hotspot((511,511),512,24),(23,23))
        self.assertEqual(map_hotspot((0,0),512,24),(0,0))
        self.assertEqual(map_hotspot((12,12),24,48),(25,25))
    def test_small_cursor_render(self):
        im=Image.new("RGBA",(640,960),(0,0,0,0))
        ImageDraw.Draw(im).ellipse((20,20,600,900),fill=(160,80,40,255))
        original=im.tobytes()
        small=canvas_image(im,24,True)
        self.assertEqual(small.size,(24,24));self.assertEqual(im.tobytes(),original)
        self.assertEqual(small.getchannel("A").tobytes(),canvas_image(im,24,False).getchannel("A").tobytes())
        self.assertGreater(sum(0<a<255 for a in small.getchannel("A").getdata()),0)
    def test_pick_background(self):
        im=Image.new("RGBA",(60,60),"white")
        ImageDraw.Draw(im).rectangle((15,15,45,45),outline="black",width=4)
        local=remove_selected_color(im,(0,0),15,False)
        self.assertEqual(local.getpixel((30,30))[3],255)
        all_matches=remove_selected_color(im,(0,0),15,True)
        self.assertEqual(all_matches.getpixel((30,30))[3],0)
        self.assertEqual(all_matches.getpixel((16,16))[3],255)
    def test_mixed_background_rejected(self):
        im=Image.new("RGBA",(40,40),"red")
        ImageDraw.Draw(im).rectangle((20,0,39,39),fill="blue")
        with self.assertRaisesRegex(ValueError,"Mixed photo"):
            remove_background(im)
    def test_outline(self):
        im=Image.new("RGBA",(60,60),"white")
        ImageDraw.Draw(im).rectangle((10,10,49,49),fill="black")
        out=polygon_cutout(im,[(10,10),(49,10),(49,49),(10,49)])
        self.assertLess(out.width,60)
        self.assertEqual(out.getpixel((out.width//2,out.height//2)),(0,0,0,255))
    def test_master_roundtrip(self):
        src=Image.new("RGBA",(400,250),"red")
        key=self.lib.add("Large master",canvas_image(src,24), (1,1),src)
        self.assertEqual(self.lib.master(key).size,(400,250))
        p=self.root/"backup-with-master.pdrop";self.lib.export(p,[key])
        dest=Library(self.root/"dest");dest.import_pack(p)
        k=next(iter(dest.data["items"]))
        self.assertEqual(dest.image(k).size,(24,24));self.assertEqual(dest.master(k).size,(400,250))
    def test_optional_smart_cutout(self):
        try:import cv2
        except ImportError:self.skipTest("Optional OpenCV module not available")
        im=Image.new("RGBA",(100,100),"white")
        ImageDraw.Draw(im).ellipse((30,30,69,69),fill="black")
        out=smart_cutout(im,(20,20,80,80))
        self.assertLess(out.width,90)
        self.assertGreater(out.getpixel((out.width//2,out.height//2))[3],200)
if __name__=="__main__":unittest.main()
